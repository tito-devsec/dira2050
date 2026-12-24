"""Dira Tracker: sector goals as an image card plus a short text summary."""

from __future__ import annotations

from sqlalchemy import select

from ..db.models import Sector
from ..knowledge.text import normalize
from ..whatsapp.limits import clip
from ..whatsapp.types import Button, ListRow, ListSection, OutButtons, OutImage, OutList
from . import copy as C
from .charts import sector_image
from .context import Ctx


async def sectors(ctx: Ctx) -> list[Sector]:
    return list(
        (await ctx.session.execute(select(Sector).where(Sector.is_active.is_(True)).order_by(Sector.sort_order, Sector.id)))
        .scalars()
        .all()
    )


async def show_list(ctx: Ctx) -> None:
    rows = [
        ListRow(id=f"sector:{s.slug}", title=f"{s.emoji} {s.name}", description=clip(s.summary, 72))
        for s in await sectors(ctx)
    ]
    if not rows:
        ctx.menu("Dira Tracker inaandaliwa — itakuwa tayari hivi karibuni 🙂")
        return
    ctx.say(OutList(body=ctx.pick("tracker_intro"), button="Chagua sekta", sections=[ListSection(rows=rows)]))
    ctx.set_state("tracker")


async def show_sector(ctx: Ctx, slug: str) -> None:
    sector = (await ctx.session.execute(select(Sector).where(Sector.slug == slug))).scalar_one_or_none()
    if sector is None or not sector.is_active:
        await show_list(ctx)
        return
    lines = [f"{sector.emoji} *{sector.name}*", "", sector.summary, ""]
    for fig in sector.figures or []:
        lines.append(f"• *{fig.get('value', '')}* {fig.get('label', '')}")
    if sector.source_note:
        lines += ["", f"📄 _Chanzo: {sector.source_note}_"]
    image = sector_image(sector, ctx.settings.media_dir)
    ctx.say(OutImage(path=str(image), caption=clip("\n".join(lines), 1024)))
    ctx.say(
        OutButtons(
            body=ctx.pick("tracker_next"),
            buttons=[Button("menu:tracker", C.BUTTONS["other_sector"]), Button("menu:ai", C.BUTTONS["ask_ai"]),
                     Button("menu:home", C.BUTTONS["menu"])],
        )
    )
    ctx.set_state("tracker")


async def match_sector(ctx: Ctx, text: str) -> str | None:
    t = normalize(text)
    if len(t) < 3:
        return None
    for s in await sectors(ctx):
        names = {normalize(s.name), s.slug}
        if t in names or any(n.startswith(t) for n in names if len(t) >= 4):
            return s.slug
    return None
