"""WhatsApp Cloud API (Meta Graph API) transport.

Only needs META_ACCESS_TOKEN + META_PHONE_NUMBER_ID to go live. Implements:
- read receipts + typing indicator  (POST /{phone_id}/messages, status=read)
- text / buttons / list / image / template messages, with reply-quoting
- sending by phone (`to`) or by business-scoped user id (`recipient`)
- media upload with a cached media id
- retries with backoff on rate limits and transient errors
"""

from __future__ import annotations

import asyncio
import logging
import random
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import select

from ..db import session_factory, utcnow
from ..db.models import MediaAsset
from .limits import CAPTION, clip, enforce
from .transport import TransportError
from .types import (
    OutButtons,
    OutImage,
    OutList,
    OutMessage,
    OutTemplate,
    OutText,
    Recipient,
)

log = logging.getLogger("sauti.meta")

# Graph / WhatsApp error codes worth retrying (rate limits and transient faults).
RETRYABLE_CODES = {1, 2, 4, 17, 341, 80007, 130429, 131000, 131016, 131056, 133004}
MEDIA_ID_TTL = timedelta(days=25)  # Meta keeps uploaded media for 30 days


def build_message_payload(recipient: Recipient, message: OutMessage, *, reply_to: str | None = None,
                          media_id: str | None = None) -> dict[str, Any]:
    """The JSON body for POST /{phone_number_id}/messages."""
    message = enforce(message)
    payload: dict[str, Any] = {"messaging_product": "whatsapp", "recipient_type": "individual"}
    if recipient.wa_id:
        payload["to"] = recipient.wa_id
    else:
        payload["recipient"] = recipient.bsuid  # BSUID-only (username) users
    if reply_to:
        payload["context"] = {"message_id": reply_to}

    if isinstance(message, OutText):
        payload["type"] = "text"
        payload["text"] = {"body": message.body, "preview_url": message.preview_url}
    elif isinstance(message, OutButtons):
        inter: dict[str, Any] = {
            "type": "button",
            "body": {"text": message.body},
            "action": {"buttons": [{"type": "reply", "reply": {"id": b.id, "title": b.title}} for b in message.buttons]},
        }
        if message.header:
            inter["header"] = {"type": "text", "text": message.header}
        if message.footer:
            inter["footer"] = {"text": message.footer}
        payload["type"] = "interactive"
        payload["interactive"] = inter
    elif isinstance(message, OutList):
        sections = []
        for sec in message.sections:
            entry: dict[str, Any] = {"rows": []}
            if sec.title:
                entry["title"] = sec.title
            for r in sec.rows:
                row: dict[str, Any] = {"id": r.id, "title": r.title}
                if r.description:
                    row["description"] = r.description
                entry["rows"].append(row)
            sections.append(entry)
        if len(sections) > 1:
            for i, sec in enumerate(sections):
                sec.setdefault("title", f"Sehemu {i + 1}")
        inter = {"type": "list", "body": {"text": message.body}, "action": {"button": message.button, "sections": sections}}
        if message.header:
            inter["header"] = {"type": "text", "text": message.header}
        if message.footer:
            inter["footer"] = {"text": message.footer}
        payload["type"] = "interactive"
        payload["interactive"] = inter
    elif isinstance(message, OutImage):
        if not media_id:
            raise ValueError("media_id is required to send an image")
        image: dict[str, Any] = {"id": media_id}
        if message.caption:
            image["caption"] = clip(message.caption, CAPTION)
        payload["type"] = "image"
        payload["image"] = image
    elif isinstance(message, OutTemplate):
        payload["type"] = "template"
        payload["template"] = {"name": message.name, "language": {"code": message.language}}
        if message.components:
            payload["template"]["components"] = message.components
    else:  # pragma: no cover
        raise TypeError(f"Unsupported message type: {type(message).__name__}")
    return payload


def build_read_payload(wamid: str, *, typing: bool) -> dict[str, Any]:
    payload: dict[str, Any] = {"messaging_product": "whatsapp", "status": "read", "message_id": wamid}
    if typing:
        payload["typing_indicator"] = {"type": "text"}
    return payload


def _parse_error(resp: httpx.Response) -> TransportError:
    try:
        err = resp.json().get("error", {})
    except ValueError:
        err = {}
    code = err.get("code")
    details = err.get("error_data") or {}
    message = err.get("message") or f"HTTP {resp.status_code}"
    if details.get("details"):
        message = f"{message}: {details['details']}"
    retryable = resp.status_code == 429 or resp.status_code >= 500 or code in RETRYABLE_CODES
    return TransportError(message, code=code, status=resp.status_code, retryable=retryable, details=err)


class MetaCloudTransport:
    name = "meta"

    def __init__(self, *, access_token: str, phone_number_id: str, api_base: str = "https://graph.facebook.com",
                 graph_version: str = "v27.0", media_dir: Path | None = None, client: httpx.AsyncClient | None = None,
                 max_attempts: int = 4, backoff_base: float = 0.6) -> None:
        self.base = f"{api_base.rstrip('/')}/{graph_version}"
        self.phone_number_id = phone_number_id
        self.media_dir = media_dir
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        self._headers = {"Authorization": f"Bearer {access_token}"}
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=5.0))
        self._own_client = client is None

    async def aclose(self) -> None:
        if self._own_client:
            await self._client.aclose()

    # ---------------------------------------------------------------- http

    async def _post(self, path: str, *, json: dict | None = None, data: dict | None = None,
                    files: dict | None = None) -> dict:
        url = f"{self.base}/{path}"
        last: TransportError | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                resp = await self._client.post(url, headers=self._headers, json=json, data=data, files=files)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last = TransportError(f"network error: {exc}", retryable=True)
            else:
                if resp.status_code < 400:
                    return resp.json()
                last = _parse_error(resp)
                if not last.retryable:
                    raise last
            if attempt < self.max_attempts:
                delay = self.backoff_base * (2 ** (attempt - 1)) * random.uniform(0.8, 1.25)
                log.warning("meta: %s (attempt %s/%s), retrying in %.1fs", last, attempt, self.max_attempts, delay)
                await asyncio.sleep(delay)
        assert last is not None
        raise last

    # ----------------------------------------------------------- transport

    async def mark_read(self, recipient: Recipient, wamid: str, *, typing: bool = False) -> bool:
        try:
            result = await self._post(f"{self.phone_number_id}/messages", json=build_read_payload(wamid, typing=typing))
            return bool(result.get("success", True))
        except TransportError as exc:
            # Read receipts / typing are cosmetic: never let them block a reply.
            log.info("meta: mark_read failed for %s: %s", wamid, exc)
            return False

    async def send(self, recipient: Recipient, message: OutMessage, *, reply_to: str | None = None) -> str:
        media_id = None
        if isinstance(message, OutImage):
            media_id = await self.media_id_for(Path(message.path))
        body = build_message_payload(recipient, message, reply_to=reply_to, media_id=media_id)
        result = await self._post(f"{self.phone_number_id}/messages", json=body)
        messages = result.get("messages") or [{}]
        return messages[0].get("id") or ""

    async def upload_media(self, data: bytes, mime: str, filename: str) -> str:
        result = await self._post(
            f"{self.phone_number_id}/media",
            data={"messaging_product": "whatsapp", "type": mime},
            files={"file": (filename, data, mime)},
        )
        media_id = result.get("id")
        if not media_id:
            raise TransportError("media upload returned no id")
        return media_id

    async def media_id_for(self, path: Path) -> str:
        """Upload an image once and reuse its media id until it is close to expiring."""
        import hashlib

        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        async with session_factory()() as session:
            asset = (await session.execute(select(MediaAsset).where(MediaAsset.sha256 == digest))).scalar_one_or_none()
            fresh = asset and asset.meta_media_id and asset.uploaded_at and utcnow() - asset.uploaded_at < MEDIA_ID_TTL
            if fresh:
                return asset.meta_media_id  # type: ignore[return-value]
            media_id = await self.upload_media(data, mime, path.name)
            if asset is None:
                rel = str(path.relative_to(self.media_dir)) if self.media_dir and path.is_relative_to(self.media_dir) else str(path)
                asset = MediaAsset(sha256=digest, path=rel, mime=mime)
                session.add(asset)
            asset.meta_media_id = media_id
            asset.uploaded_at = utcnow()
            await session.commit()
            return media_id
