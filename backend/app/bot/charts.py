"""Dira Tracker sector cards (PNG), drawn from the sector's figures in the database.

A chart uploaded by the designer (Sector.chart_path) always wins; otherwise a
clean card in the Tanzania flag colours is generated and cached on disk.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..db.models import Sector

GREEN = (30, 181, 58)
YELLOW = (252, 209, 22)
BLACK = (0, 0, 0)
BLUE = (0, 163, 221)
INK = (11, 11, 11)
MUTED = (96, 100, 98)
PANEL = (244, 245, 244)
WHITE = (255, 255, 255)

W, H = 1200, 900


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int, max_lines: int) -> list[str]:  # noqa: ANN001
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
        if len(lines) == max_lines:
            break
    if line and len(lines) < max_lines:
        lines.append(line)
    if len(lines) == max_lines and " ".join(lines) != " ".join(words):
        lines[-1] = lines[-1].rstrip(".,;") + "…"
    return lines


def _bold(draw: ImageDraw.ImageDraw, xy, text: str, font, fill) -> None:  # noqa: ANN001
    draw.text(xy, text, font=font, fill=fill, stroke_width=1, stroke_fill=fill)


def _fingerprint(sector: Sector) -> str:
    data = json.dumps([sector.name, sector.summary, sector.figures, sector.source_note], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(data.encode("utf-8")).hexdigest()[:12]


def render_sector_card(sector: Sector, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{sector.slug}-{_fingerprint(sector)}.png"
    if path.exists():
        return path

    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    # flag band: green | yellow-black-yellow diagonal | blue
    d.polygon([(0, 0), (W, 0), (W, 150), (0, 150)], fill=GREEN)
    d.polygon([(W * 0.55, 150), (W * 0.78, 0), (W, 0), (W, 150)], fill=BLUE)
    d.polygon([(W * 0.50, 150), (W * 0.73, 0), (W * 0.80, 0), (W * 0.57, 150)], fill=YELLOW)
    d.polygon([(W * 0.53, 150), (W * 0.755, 0), (W * 0.775, 0), (W * 0.545, 150)], fill=BLACK)

    _bold(d, (60, 42), "DIRA TRACKER", _font(30), BLACK)
    d.text((60, 86), "Sauti 2050 · Dira ya Taifa ya Maendeleo 2050", font=_font(24), fill=BLACK)

    _bold(d, (60, 190), sector.name, _font(64), INK)
    y = 280
    for line in _wrap(d, sector.summary, _font(28), W - 120, 3):
        d.text((60, y), line, font=_font(28), fill=MUTED)
        y += 40

    figures = (sector.figures or [])[:4]
    cols = 2 if len(figures) > 1 else 1
    gap, top = 28, max(y + 30, 420)
    card_w = (W - 120 - gap * (cols - 1)) // cols
    rows = (len(figures) + cols - 1) // cols or 1
    card_h = min(175, (H - top - 110 - gap * (rows - 1)) // rows)
    for i, fig in enumerate(figures):
        r, c = divmod(i, cols)
        x0 = 60 + c * (card_w + gap)
        y0 = top + r * (card_h + gap)
        d.rounded_rectangle((x0, y0, x0 + card_w, y0 + card_h), radius=26, fill=PANEL)
        d.rounded_rectangle((x0, y0, x0 + 12, y0 + card_h), radius=6, fill=(GREEN, YELLOW, BLUE, BLACK)[i % 4])
        _bold(d, (x0 + 36, y0 + 22), str(fig.get("value", "")), _font(54), INK)
        ly = y0 + 92
        for line in _wrap(d, str(fig.get("label", "")), _font(24), card_w - 60, 2):
            d.text((x0 + 36, ly), line, font=_font(24), fill=MUTED)
            ly += 30

    source = sector.source_note or "; ".join(sorted({str(f.get("source")) for f in figures if f.get("source")}))
    d.line((60, H - 80, W - 60, H - 80), fill=(225, 227, 225), width=2)
    d.text((60, H - 62), f"Chanzo: {source}"[:120], font=_font(22), fill=MUTED)
    img.save(path, "PNG", optimize=True)
    return path


def sector_image(sector: Sector, media_dir: Path) -> Path:
    if sector.chart_path:
        uploaded = media_dir / sector.chart_path
        if uploaded.exists():
            return uploaded
    return render_sector_card(sector, media_dir / "sectors")
