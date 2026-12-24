"""WhatsApp Cloud API field limits, enforced before anything is sent."""

from __future__ import annotations

from .types import (
    Button,
    ListRow,
    ListSection,
    OutButtons,
    OutList,
    OutMessage,
    OutText,
)

TEXT_BODY = 4096
INTERACTIVE_BODY = 1024
HEADER_TEXT = 60
FOOTER_TEXT = 60
CAPTION = 1024
MAX_BUTTONS = 3
BUTTON_TITLE = 20
BUTTON_ID = 256
LIST_BUTTON = 20
LIST_ROWS_TOTAL = 10
LIST_SECTIONS = 10
SECTION_TITLE = 24
ROW_TITLE = 24
ROW_DESCRIPTION = 72
ROW_ID = 200


def clip(text: str | None, limit: int) -> str | None:
    """Trim to `limit` characters on a word boundary, adding an ellipsis."""
    if text is None:
        return None
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    space = cut.rfind(" ")
    if space > limit * 0.6:
        cut = cut[:space]
    return cut.rstrip(" ,.;:-") + "…"


def enforce(msg: OutMessage) -> OutMessage:
    """Return a copy of `msg` that fits WhatsApp's limits."""
    if isinstance(msg, OutText):
        return OutText(body=clip(msg.body, TEXT_BODY) or "", preview_url=msg.preview_url, quote=msg.quote)
    if isinstance(msg, OutButtons):
        buttons = [Button(id=b.id[:BUTTON_ID], title=clip(b.title, BUTTON_TITLE) or "") for b in msg.buttons[:MAX_BUTTONS]]
        return OutButtons(
            body=clip(msg.body, INTERACTIVE_BODY) or "",
            buttons=buttons,
            header=clip(msg.header, HEADER_TEXT),
            footer=clip(msg.footer, FOOTER_TEXT),
            quote=msg.quote,
        )
    if isinstance(msg, OutList):
        sections: list[ListSection] = []
        remaining = LIST_ROWS_TOTAL
        for sec in msg.sections[:LIST_SECTIONS]:
            rows = [
                ListRow(id=r.id[:ROW_ID], title=clip(r.title, ROW_TITLE) or "", description=clip(r.description, ROW_DESCRIPTION))
                for r in sec.rows[:remaining]
            ]
            remaining -= len(rows)
            if rows:
                sections.append(ListSection(rows=rows, title=clip(sec.title, SECTION_TITLE)))
            if remaining <= 0:
                break
        return OutList(
            body=clip(msg.body, INTERACTIVE_BODY) or "",
            button=clip(msg.button, LIST_BUTTON) or "Chagua",
            sections=sections,
            header=clip(msg.header, HEADER_TEXT),
            footer=clip(msg.footer, FOOTER_TEXT),
            quote=msg.quote,
        )
    return msg
