"""Jinja2 templates shared by the admin dashboard and public pages."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

from ..bot.copy import TZ
from ..bot.regions import AGE_GROUPS, region_name
from .insights import MONTHS_SHORT, audit_phrase, audit_target, time_ago

TEMPLATE_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

# Sidebar menu: (active key, url, icon id in static/icons.svg, label, nav_state counter shown as a badge)
NAV = [
    ("dashboard", "/admin", "dashboard", "Muhtasari", None),
    ("simulator", "/admin/simulator", "simulator", "Simulator", None),
    ("answers", "/admin/answers", "review", "Kagua majibu", "unreviewed"),
    ("documents", "/admin/documents", "documents", "Nyaraka", "docs_pending"),
    ("curated", "/admin/curated", "curated", "Majibu rasmi", None),
    ("polls", "/admin/polls", "polls", "Kura", None),
    ("tracker", "/admin/tracker", "tracker", "Dira Tracker", None),
    ("reminders", "/admin/reminders", "reminders", "Vikumbusho", None),
    ("audit", "/admin/audit", "audit", "Kumbukumbu", None),
]

_ASSET_CACHE: dict[str, tuple[int, str]] = {}


def asset(path: str) -> str:
    """URL of a static file with a content hash, so browsers may cache it for a year."""
    file = STATIC_DIR / path
    try:
        mtime = file.stat().st_mtime_ns
    except OSError:
        return f"/admin/static/{path}"
    cached = _ASSET_CACHE.get(path)
    if cached is None or cached[0] != mtime:
        cached = (mtime, hashlib.sha256(file.read_bytes()).hexdigest()[:10])
        _ASSET_CACHE[path] = cached
    return f"/admin/static/{path}?v={cached[1]}"


def _local(dt: datetime | None, fmt: str | None = None) -> str:
    if not dt:
        return "—"
    local = dt.astimezone(TZ)
    if fmt:
        return local.strftime(fmt)
    return f"{local.day} {MONTHS_SHORT[local.month - 1]} {local.year}, {local:%H:%M}"


def _pct(part: float, whole: float) -> str:
    return f"{round(100 * part / whole)}%" if whole else "0%"


def _num(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:,}" if isinstance(value, int) else f"{value:,.1f}"


def _highlight(text: str | None, term: str | None) -> Markup:
    """Escape text and wrap each case-insensitive match of term in <mark>."""
    text = str(text or "")
    if not term:
        return escape(text)
    parts, last = [], 0
    for m in re.finditer(re.escape(term), text, re.IGNORECASE):
        parts += [escape(text[last:m.start()]), Markup("<mark>%s</mark>") % m.group(0)]
        last = m.end()
    parts.append(escape(text[last:]))
    return Markup("").join(parts)


templates.env.filters["local"] = _local
templates.env.filters["hl"] = _highlight
templates.env.filters["pct"] = _pct
templates.env.filters["num"] = _num
templates.env.filters["ago"] = time_ago
templates.env.globals["asset"] = asset
templates.env.globals["NAV"] = NAV
templates.env.globals["region_name"] = lambda code: region_name(code) or (code or "Haijulikani")
templates.env.globals["age_label"] = lambda code: AGE_GROUPS.get(code or "", "Haijulikani")
templates.env.globals["role_label"] = lambda role: {"admin": "Msimamizi mkuu", "staff": "Mhariri wa maudhui"}.get(role, role)
templates.env.globals["audit_phrase"] = audit_phrase
templates.env.globals["audit_target"] = audit_target


STATUS_LABELS = {
    "answered": "Imejibiwa", "curated": "Jibu rasmi", "no_info": "Haikupata taarifa", "off_topic": "Nje ya mada",
    "refused": "Imezuiwa", "error": "Hitilafu", "unreviewed": "Haijakaguliwa", "good": "Nzuri", "flagged": "Imeripotiwa",
    "corrected": "Imesahihishwa", "promoted": "Imekuwa jibu rasmi", "approved": "Imeidhinishwa",
    "archived": "Imewekwa kando", "pending": "Inasubiri", "rejected": "Imekataliwa", "draft": "Rasimu", "active": "Hai",
    "closed": "Imefungwa", "running": "Inaendelea", "done": "Imekamilika", "failed": "Imeshindwa",
}
templates.env.filters["label"] = lambda key: STATUS_LABELS.get(key, key)
