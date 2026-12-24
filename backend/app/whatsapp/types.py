"""Typed shapes for WhatsApp traffic: what arrives (webhooks) and what the bot sends."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

# ------------------------------------------------------------------ inbound


@dataclass(slots=True)
class IncomingMessage:
    wamid: str
    type: str  # text|interactive|button|image|audio|video|document|sticker|location|contacts|reaction|system|unsupported
    wa_id: str | None = None  # phone number ("from"); may be missing for username users
    bsuid: str | None = None  # business-scoped user id ("from_user_id")
    parent_bsuid: str | None = None
    profile_name: str | None = None
    username: str | None = None
    text: str | None = None  # text body, caption, or tapped button/row title
    reply_id: str | None = None  # id of the tapped button / list row, or template button payload
    context_wamid: str | None = None  # the message the user replied to (quoted)
    forwarded: bool = False
    timestamp: datetime | None = None
    phone_number_id: str | None = None  # our business number that received it
    reaction: dict[str, Any] | None = None
    location: dict[str, Any] | None = None
    system: dict[str, Any] | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def is_interactive(self) -> bool:
        return self.reply_id is not None

    @property
    def sim_key(self) -> str:
        return self.wa_id or self.bsuid or ""


@dataclass(slots=True)
class StatusUpdate:
    wamid: str
    status: str  # sent|delivered|read|failed
    timestamp: datetime | None = None
    recipient_wa_id: str | None = None
    recipient_bsuid: str | None = None
    errors: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class WebhookBatch:
    messages: list[IncomingMessage] = field(default_factory=list)
    statuses: list[StatusUpdate] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)


# ----------------------------------------------------------------- outbound


@dataclass(slots=True, frozen=True)
class Recipient:
    """Who to send to. Phone (wa_id) is used when known, otherwise the BSUID."""

    wa_id: str | None = None
    bsuid: str | None = None
    is_test: bool = False

    def __post_init__(self) -> None:
        if not (self.wa_id or self.bsuid):
            raise ValueError("Recipient needs a wa_id or a bsuid")

    @property
    def key(self) -> str:
        return self.wa_id or self.bsuid or ""


@dataclass(slots=True)
class Button:
    id: str
    title: str


@dataclass(slots=True)
class ListRow:
    id: str
    title: str
    description: str | None = None


@dataclass(slots=True)
class ListSection:
    rows: list[ListRow]
    title: str | None = None


@dataclass(slots=True)
class OutText:
    body: str
    preview_url: bool = False
    quote: bool = False  # reply-quote the user's message


@dataclass(slots=True)
class OutButtons:
    body: str
    buttons: list[Button]
    header: str | None = None
    footer: str | None = None
    quote: bool = False


@dataclass(slots=True)
class OutList:
    body: str
    button: str
    sections: list[ListSection]
    header: str | None = None
    footer: str | None = None
    quote: bool = False


@dataclass(slots=True)
class OutImage:
    path: str  # absolute path of a local PNG/JPEG
    caption: str | None = None
    quote: bool = False


@dataclass(slots=True)
class OutTemplate:
    name: str
    language: str
    components: list[dict[str, Any]]
    preview: str  # human-readable text (logs, simulator)
    quote: bool = False


OutMessage = OutText | OutButtons | OutList | OutImage | OutTemplate


def out_kind(msg: OutMessage) -> str:
    return {
        OutText: "text",
        OutButtons: "buttons",
        OutList: "list",
        OutImage: "image",
        OutTemplate: "template",
    }[type(msg)]


def out_preview(msg: OutMessage) -> str:
    """Plain-text rendering used for logs, the outbound table and the simulator."""
    if isinstance(msg, OutText):
        return msg.body
    if isinstance(msg, OutButtons):
        return msg.body + "\n" + " | ".join(f"[{b.title}]" for b in msg.buttons)
    if isinstance(msg, OutList):
        rows = [r.title for s in msg.sections for r in s.rows]
        return msg.body + f"\n[{msg.button}] " + ", ".join(rows)
    if isinstance(msg, OutImage):
        return f"[picha] {msg.caption or ''}".strip()
    return msg.preview
