"""Simulator transport: plays WhatsApp locally, so the full bot works before Meta approval.

Every read receipt, typing indicator and message is stored as a SimEvent; the
admin "Simulator" page renders them like a WhatsApp chat (✓✓ turning blue,
"inaandika…", split messages, buttons and lists you can tap).
"""

from __future__ import annotations

import shutil
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any

from ..db import session_factory
from ..db.models import SimEvent
from .limits import enforce
from .types import (
    OutButtons,
    OutImage,
    OutList,
    OutMessage,
    OutTemplate,
    OutText,
    Recipient,
    out_kind,
)

TYPING_SECONDS = 25  # same lifetime as the real WhatsApp typing indicator


def serialize(message: OutMessage, media_url: str | None = None) -> dict[str, Any]:
    message = enforce(message)
    data: dict[str, Any] = {"type": out_kind(message)}
    if isinstance(message, OutText):
        data["body"] = message.body
    elif isinstance(message, OutButtons):
        data.update(body=message.body, header=message.header, footer=message.footer,
                    buttons=[asdict(b) for b in message.buttons])
    elif isinstance(message, OutList):
        data.update(body=message.body, header=message.header, footer=message.footer, button=message.button,
                    sections=[{"title": s.title, "rows": [asdict(r) for r in s.rows]} for s in message.sections])
    elif isinstance(message, OutImage):
        data.update(caption=message.caption, url=media_url)
    elif isinstance(message, OutTemplate):
        data.update(body=message.preview, template=message.name)
    return data


class SimulatorTransport:
    name = "simulator"

    def __init__(self, media_dir: Path, media_url_prefix: str = "/media") -> None:
        self.media_dir = media_dir
        self.media_url_prefix = media_url_prefix.rstrip("/")

    async def aclose(self) -> None:
        return None

    async def _emit(self, recipient: Recipient, kind: str, data: dict[str, Any]) -> None:
        async with session_factory()() as session:
            session.add(SimEvent(sim_user=recipient.key, kind=kind, data=data))
            await session.commit()

    def _media_url(self, path: Path) -> str:
        try:
            rel = path.resolve().relative_to(self.media_dir.resolve())
        except ValueError:
            target = self.media_dir / "sim" / path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            rel = target.relative_to(self.media_dir)
        return f"{self.media_url_prefix}/{rel.as_posix()}"

    async def mark_read(self, recipient: Recipient, wamid: str, *, typing: bool = False) -> bool:
        await self._emit(recipient, "read", {"wamid": wamid, "typing": typing, "typing_seconds": TYPING_SECONDS})
        return True

    async def send(self, recipient: Recipient, message: OutMessage, *, reply_to: str | None = None) -> str:
        wamid = f"wamid.SIM.{uuid.uuid4().hex}"
        media_url = self._media_url(Path(message.path)) if isinstance(message, OutImage) else None
        await self._emit(recipient, "out", {"wamid": wamid, "reply_to": reply_to, "message": serialize(message, media_url)})
        return wamid
