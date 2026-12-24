"""Sauti Yangu: the weekly poll — one vote per person, results by region."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Poll, PollVote
from ..knowledge.text import normalize
from ..whatsapp.types import (
    Button,
    ListRow,
    ListSection,
    OutButtons,
    OutList,
    OutMessage,
    OutText,
)
from . import copy as C
from .context import Ctx
from .regions import region_name


async def active_poll(session: AsyncSession) -> Poll | None:
    return (
        await session.execute(select(Poll).where(Poll.status == "active").order_by(Poll.activated_at.desc()).limit(1))
    ).scalar_one_or_none()


async def tally(session: AsyncSession, poll: Poll, region_code: str | None = None) -> tuple[dict[str, int], int]:
    stmt = select(PollVote.option_id, func.count(PollVote.id)).where(PollVote.poll_id == poll.id)
    if region_code:
        stmt = stmt.where(PollVote.region_code == region_code)
    counts = {opt: n for opt, n in (await session.execute(stmt.group_by(PollVote.option_id))).all()}
    return counts, sum(counts.values())


def _bar(share: float, width: int = 8) -> str:
    filled = round(share * width)
    return "▓" * filled + "░" * (width - filled)


async def results_text(ctx: Ctx, poll: Poll) -> str:
    region = ctx.user.region_code
    counts, total = await tally(ctx.session, poll, region)
    if region and total >= ctx.settings.poll_min_regional_votes:
        header = ctx.pick("poll_results_region", region=region_name(region) or region)
    else:
        counts, total = await tally(ctx.session, poll)
        header = ctx.pick("poll_results_national")
    lines = [header, ""]
    ranked = sorted(poll.options, key=lambda o: counts.get(o["id"], 0), reverse=True)
    for opt in ranked:
        share = counts.get(opt["id"], 0) / total if total else 0.0
        lines.append(f"{_bar(share)} {round(share * 100)}% · {opt['label']}")
    lines.append("")
    lines.append(f"_Kura {total} hadi sasa_")
    return "\n".join(lines)


def poll_message(ctx: Ctx, poll: Poll) -> OutMessage:
    return build_poll_message(poll, ctx.pick("poll_intro", question=poll.question))


def build_poll_message(poll: Poll, body: str) -> OutMessage:
    options = poll.options
    if len(options) <= 3 and all(len(o["label"]) <= 20 for o in options):
        return OutButtons(body=body, buttons=[Button(f"vote:{poll.id}:{o['id']}", o["label"]) for o in options])
    rows = [ListRow(id=f"vote:{poll.id}:{o['id']}", title=o["label"][:24], description=o["label"] if len(o["label"]) > 24 else None)
            for o in options]
    return OutList(body=body, button="Chagua jibu", sections=[ListSection(rows=rows)])


def _after_buttons(body: str) -> OutButtons:
    return OutButtons(body=body, buttons=[Button("menu:ai", C.BUTTONS["ai"]), Button("menu:tracker", C.BUTTONS["tracker"]),
                                          Button("menu:home", C.BUTTONS["menu"])])


async def _existing_vote(ctx: Ctx, poll: Poll) -> PollVote | None:
    return (
        await ctx.session.execute(select(PollVote).where(PollVote.poll_id == poll.id, PollVote.user_id == ctx.user.id))
    ).scalar_one_or_none()


async def show(ctx: Ctx) -> None:
    if ctx.user.consent != "granted":
        ctx.say(OutButtons(body=ctx.pick("poll_needs_consent"),
                           buttons=[Button("consent:yes", C.BUTTONS["consent_now"]), Button("menu:home", C.BUTTONS["menu"])]))
        return
    poll = await active_poll(ctx.session)
    if poll is None:
        ctx.say(_after_buttons(ctx.pick("poll_none")))
        ctx.set_state("menu")
        return
    vote = await _existing_vote(ctx, poll)
    if vote:
        text = ctx.pick("poll_already", option=poll.option_label(vote.option_id) or vote.option_id)
        ctx.say(_after_buttons(f"{text}\n\n{await results_text(ctx, poll)}"))
        ctx.set_state("menu")
        return
    ctx.say(poll_message(ctx, poll))
    ctx.data["poll_id"] = poll.id
    ctx.set_state("poll")


async def vote(ctx: Ctx, poll_id: int, option_id: str) -> None:
    poll = await ctx.session.get(Poll, poll_id)
    if poll is None or poll.status != "active":
        ctx.say(_after_buttons("Kura hiyo imeshafungwa 🙂 " + ctx.pick("poll_none")))
        ctx.set_state("menu")
        return
    if ctx.user.consent != "granted":
        await show(ctx)
        return
    if poll.option_label(option_id) is None:
        ctx.say(OutText(ctx.pick("poll_unknown_option")))
        ctx.say(poll_message(ctx, poll))
        return
    existing = await _existing_vote(ctx, poll)
    if existing:
        text = ctx.pick("poll_already", option=poll.option_label(existing.option_id) or existing.option_id)
    else:
        ctx.session.add(PollVote(poll_id=poll.id, user_id=ctx.user.id, option_id=option_id,
                                 region_code=ctx.user.region_code, age_group=ctx.user.age_group))
        await ctx.session.flush()
        text = ctx.pick("poll_thanks", name_comma=ctx.name_comma())
    ctx.say(_after_buttons(f"{text}\n\n{await results_text(ctx, poll)}"))
    ctx.data.pop("poll_id", None)
    ctx.set_state("menu")


def match_option(poll: Poll, text: str) -> str | None:
    t = normalize(text)
    if t.isdigit() and 1 <= int(t) <= len(poll.options):
        return poll.options[int(t) - 1]["id"]
    for opt in poll.options:
        label = normalize(opt["label"])
        if t == label or (len(t) >= 4 and (t in label or label in t)):
            return opt["id"]
    return None

