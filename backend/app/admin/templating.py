"""Jinja2 templates shared by the admin dashboard and public pages."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates

from ..bot.copy import TZ
from ..bot.regions import AGE_GROUPS, region_name

TEMPLATE_DIR = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


def _local(dt: datetime | None, fmt: str = "%d %b %Y, %H:%M") -> str:
    return dt.astimezone(TZ).strftime(fmt) if dt else "—"


def _pct(part: float, whole: float) -> str:
    return f"{round(100 * part / whole)}%" if whole else "0%"


templates.env.filters["local"] = _local
templates.env.filters["pct"] = _pct
templates.env.globals["region_name"] = lambda code: region_name(code) or (code or "Haijulikani")
templates.env.globals["age_label"] = lambda code: AGE_GROUPS.get(code or "", "Haijulikani")


STATUS_LABELS = {
    "answered": "Imejibiwa", "curated": "Jibu rasmi", "no_info": "Haikupata taarifa", "off_topic": "Nje ya mada",
    "refused": "Imezuiwa", "error": "Hitilafu", "unreviewed": "Haijakaguliwa", "good": "Nzuri", "flagged": "Imeripotiwa",
    "corrected": "Imesahihishwa", "promoted": "Imekuwa jibu rasmi",
}
templates.env.filters["label"] = lambda key: STATUS_LABELS.get(key, key)
