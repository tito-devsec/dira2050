"""Meta webhook: signature check and payload parsing.

Handles the 2026 username changes: a user may arrive with only a BSUID
(`from_user_id` / `contacts[].user_id`) and no phone number (`from` / `wa_id`).
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime
from typing import Any

from .types import IncomingMessage, StatusUpdate, WebhookBatch


def verify_signature(app_secret: str, body: bytes, header: str | None) -> bool:
    """Check X-Hub-Signature-256 ("sha256=<hex>") against the raw request body."""
    if not app_secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.split("=", 1)[1].strip())


def sign(app_secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(app_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def _ts(value: Any) -> datetime | None:
    try:
        return datetime.fromtimestamp(int(value), tz=UTC)
    except (TypeError, ValueError, OSError):
        return None


def _contact_for(message: dict, contacts: list[dict]) -> dict:
    for c in contacts:
        if message.get("from") and c.get("wa_id") == message.get("from"):
            return c
        if message.get("from_user_id") and c.get("user_id") == message.get("from_user_id"):
            return c
    return contacts[0] if len(contacts) == 1 else {}


def _parse_message(m: dict, contacts: list[dict], phone_number_id: str | None) -> IncomingMessage | None:
    wamid = m.get("id")
    if not wamid:
        return None
    contact = _contact_for(m, contacts)
    profile = contact.get("profile") or {}
    mtype = m.get("type") or "unsupported"
    msg = IncomingMessage(
        wamid=wamid,
        type=mtype,
        wa_id=m.get("from") or contact.get("wa_id"),
        bsuid=m.get("from_user_id") or contact.get("user_id"),
        parent_bsuid=m.get("from_parent_user_id") or contact.get("parent_user_id"),
        profile_name=profile.get("name"),
        username=profile.get("username"),
        timestamp=_ts(m.get("timestamp")),
        phone_number_id=phone_number_id,
        raw=m,
    )
    ctx = m.get("context") or {}
    msg.context_wamid = ctx.get("id")
    msg.forwarded = bool(ctx.get("forwarded") or ctx.get("frequently_forwarded"))

    if mtype == "text":
        msg.text = (m.get("text") or {}).get("body")
    elif mtype == "interactive":
        inter = m.get("interactive") or {}
        kind = inter.get("type")
        if kind == "button_reply":
            reply = inter.get("button_reply") or {}
            msg.reply_id, msg.text = reply.get("id"), reply.get("title")
        elif kind == "list_reply":
            reply = inter.get("list_reply") or {}
            msg.reply_id, msg.text = reply.get("id"), reply.get("title")
        else:
            msg.type = "unsupported"
    elif mtype == "button":  # quick-reply button on a template message
        btn = m.get("button") or {}
        msg.reply_id, msg.text = btn.get("payload"), btn.get("text")
    elif mtype in ("image", "video", "document"):
        msg.text = (m.get(mtype) or {}).get("caption")
    elif mtype == "reaction":
        msg.reaction = m.get("reaction") or {}
    elif mtype == "location":
        msg.location = m.get("location") or {}
    elif mtype == "system":
        msg.system = m.get("system") or {}
    return msg


def parse_webhook(payload: dict[str, Any]) -> WebhookBatch:
    batch = WebhookBatch()
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return batch
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            if change.get("field") != "messages":
                continue
            value = change.get("value") or {}
            phone_number_id = (value.get("metadata") or {}).get("phone_number_id")
            contacts = value.get("contacts") or []
            for m in value.get("messages") or []:
                parsed = _parse_message(m, contacts, phone_number_id)
                if parsed:
                    batch.messages.append(parsed)
            for s in value.get("statuses") or []:
                if not s.get("id"):
                    continue
                batch.statuses.append(
                    StatusUpdate(
                        wamid=s["id"],
                        status=s.get("status", ""),
                        timestamp=_ts(s.get("timestamp")),
                        recipient_wa_id=s.get("recipient_id"),
                        recipient_bsuid=s.get("recipient_user_id"),
                        errors=s.get("errors") or [],
                    )
                )
            batch.errors.extend(value.get("errors") or [])
    return batch


def build_inbound_payload(
    *,
    wamid: str,
    wa_id: str | None,
    bsuid: str | None,
    name: str | None,
    text: str | None = None,
    reply_id: str | None = None,
    reply_title: str | None = None,
    reply_kind: str = "button_reply",
    phone_number_id: str = "SIMULATOR",
    timestamp: int | None = None,
) -> dict[str, Any]:
    """A Meta-shaped webhook payload (used by the simulator and tests)."""
    contact: dict[str, Any] = {"profile": {"name": name or "Mgeni"}}
    message: dict[str, Any] = {"id": wamid, "timestamp": str(timestamp or int(datetime.now(UTC).timestamp()))}
    if wa_id:
        contact["wa_id"] = wa_id
        message["from"] = wa_id
    if bsuid:
        contact["user_id"] = bsuid
        message["from_user_id"] = bsuid
    if reply_id is not None:
        if reply_kind == "template_button":
            message["type"] = "button"
            message["button"] = {"payload": reply_id, "text": reply_title or reply_id}
        else:
            message["type"] = "interactive"
            message["interactive"] = {"type": reply_kind, reply_kind: {"id": reply_id, "title": reply_title or reply_id}}
    else:
        message["type"] = "text"
        message["text"] = {"body": text or ""}
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "WABA",
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {"display_phone_number": "255000000000", "phone_number_id": phone_number_id},
                            "contacts": [contact],
                            "messages": [message],
                        },
                    }
                ],
            }
        ],
    }
