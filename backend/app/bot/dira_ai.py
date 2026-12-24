"""Dira AI: grounded answers from approved documents, split into ≤ 2 WhatsApp messages."""

from __future__ import annotations

import logging
import time
from collections import OrderedDict
from datetime import timedelta

from sqlalchemy import select

from ..ai.base import AIError, AnswerRequest, SourcePassage, Turn
from ..db.models import CuratedAnswer, QALog
from ..knowledge.index import Hit
from ..knowledge.text import detect_language
from ..whatsapp.types import Button, OutButtons, OutText
from . import copy as C
from .context import Ctx
from .regions import AGE_GROUPS, region_name
from .splitter import split_message

log = logging.getLogger("sauti.dira_ai")


def citation_groups(passages: list[SourcePassage], lang: str = "sw") -> list[tuple[str, str]]:
    """[("Dira 2050, uk. 9 na 52", url), …] — one entry per source document."""
    page, joiner = ("p.", "and") if lang == "en" else ("uk.", "na")
    grouped: OrderedDict[str, tuple[list[str], str | None]] = OrderedDict()
    for p in passages:
        pages, _ = grouped.setdefault(p.short_title, ([], p.source_url))
        if p.page_label and p.page_label not in pages:
            pages.append(p.page_label)
    out = []
    for title, (pages, url) in grouped.items():
        if not pages:
            out.append((title, url))
        elif len(pages) == 1:
            out.append((f"{title}, {page} {pages[0]}", url))
        else:
            out.append((f"{title}, {page} {', '.join(pages[:-1])} {joiner} {pages[-1]}", url))
    return out


def format_citation(passages: list[SourcePassage], lang: str = "sw") -> str:
    """"Dira 2050, uk. 9 na 52" / "Dira 2050, uk. 9; Vision 2050, uk. viii"."""
    return "; ".join(label for label, _ in citation_groups(passages, lang))


def search_language(ai, lang: str) -> str | None:  # noqa: ANN001
    """Which passages to search. The local provider copies sentences, so it may only use passages written in the
    answer language; AI models read any language and translate."""
    return lang if getattr(ai, "name", "") == "local" else None


def to_source_passages(hits: list[Hit]) -> list[SourcePassage]:
    return [
        SourcePassage(number=i + 1, chunk_id=h.passage.chunk_id, short_title=h.passage.short_title,
                      page_label=h.passage.page_label, text=h.passage.text, keyword=h.keyword, vector=h.vector,
                      language=h.passage.language, source_url=h.passage.source_url)
        for i, h in enumerate(hits)
    ]


async def _history(ctx: Ctx) -> list[Turn]:
    since = ctx.now - timedelta(hours=2)
    rows = (
        await ctx.session.execute(
            select(QALog)
            .where(QALog.user_id == ctx.user.id, QALog.created_at >= since, QALog.outcome.in_(["answered", "curated", "no_info"]))
            .order_by(QALog.created_at.desc())
            .limit(3)
        )
    ).scalars().all()
    return [Turn(question=r.question, answer=r.answer) for r in reversed(rows)]


def _log(ctx: Ctx, *, question: str, answer: str, outcome: str, parts: int = 1, sources: list | None = None,
         model: str | None = None, started: float) -> None:
    ctx.session.add(
        QALog(
            user_id=ctx.user.id, question=question[:4000], answer=answer[:8000], parts=parts, sources=sources or [],
            outcome=outcome, provider=ctx.ai.name, model=model, latency_ms=int((time.monotonic() - started) * 1000),
        )
    )


def _send_parts(ctx: Ctx, body: str, tail: str, *, quote: bool) -> int:
    s = ctx.settings
    split = split_message(body, s.max_part_chars, last_extra=len(tail) + 2 if tail else 0)
    parts = split.parts
    if tail:
        parts[-1] = f"{parts[-1]}\n\n{tail}"
    if split.overflow:
        ctx.data["more"] = split.overflow
        parts[-1] = f"{parts[-1]}\n\n{ctx.pick('more_hint')}"
    else:
        ctx.data.pop("more", None)
    for i, part in enumerate(parts):
        ctx.say(OutText(part, quote=quote and i == 0 and s.quote_question_in_answer))
    return len(parts)


async def continue_more(ctx: Ctx) -> None:
    rest = ctx.data.pop("more", None)
    if not rest:
        ctx.say(OutText(ctx.pick("no_more")))
        return
    _send_parts(ctx, rest, "", quote=False)


def _off_topic_menu(ctx: Ctx, refusal: str) -> None:
    ctx.say(OutText(refusal))
    ctx.say(
        OutButtons(
            body=ctx.pick("off_topic_menu"),
            buttons=[Button("menu:ai", C.BUTTONS["ai"]), Button("menu:tracker", C.BUTTONS["tracker"]),
                     Button("menu:poll", C.BUTTONS["poll"])],
        )
    )
    ctx.set_state("menu")


async def answer(ctx: Ctx, question: str, *, prefix: str | None = None, quote: bool = True) -> None:
    started = time.monotonic()
    user, s = ctx.user, ctx.settings
    question = question.strip()

    today = C.local_now().date()
    if user.ai_questions_date != today:
        user.ai_questions_date, user.ai_questions_count = today, 0
    if user.ai_questions_count >= s.ai_daily_question_limit:
        ctx.say(OutText(ctx.pick("ai_limit")))
        return

    moderation = await ctx.ai.moderate(question)
    if moderation.self_harm:
        ctx.say(OutText(ctx.pick("self_harm")))
        _log(ctx, question=question, answer="(ujumbe wa usalama)", outcome="refused", started=started)
        return
    if moderation.flagged:
        key = "abuse" if any(c.startswith("harassment") for c in moderation.categories) else "flagged"
        ctx.say(OutText(ctx.pick(key)))
        _log(ctx, question=question, answer=f"(imezuiwa: {', '.join(moderation.categories)})", outcome="refused", started=started)
        return

    history = await _history(ctx)
    await ctx.knowledge.refresh(_sessions(ctx))

    vector = None
    if getattr(ctx.ai, "supports_embeddings", False) and ctx.knowledge.has_vectors:
        try:
            vector = (await ctx.ai.embed([question]))[0]
        except (AIError, NotImplementedError) as exc:
            log.warning("query embedding failed: %s", exc)

    curated = ctx.knowledge.match_curated(question, vector)
    if curated:
        body = f"{prefix} {curated.answer}" if prefix else curated.answer
        tail = f"📄 _Chanzo: {curated.source_note}_" if curated.source_note and curated.source_note != "Sauti 2050" else ""
        parts = _send_parts(ctx, body, tail, quote=quote)
        row = await ctx.session.get(CuratedAnswer, curated.id)
        if row:
            row.times_used += 1
        _log(ctx, question=question, answer=curated.answer, outcome="curated", parts=parts, started=started,
             sources=[{"curated_id": curated.id}])
        ctx.set_state("ai")
        return

    lang = detect_language(question)
    hits = ctx.knowledge.search(question, vector, k=s.retrieval_top_k, lang=search_language(ctx.ai, lang))
    passages = to_source_passages(hits)
    request = AnswerRequest(question=question, passages=passages, history=history, user_name=ctx.name,
                            region=region_name(user.region_code), age_group=AGE_GROUPS.get(user.age_group or ""),
                            language=lang)

    await ctx.session.commit()  # never hold database locks while the AI module is thinking
    try:
        draft = await ctx.ai.answer(request)
    except AIError as exc:
        log.error("AI module failed: %s", exc)
        ctx.say(OutText(ctx.pick("ai_error")))
        _log(ctx, question=question, answer=str(exc)[:500], outcome="error", started=started)
        return

    user.ai_questions_count += 1
    if not draft.on_topic:
        refusal = draft.answer.strip() or ctx.pick("off_topic")
        _off_topic_menu(ctx, refusal)
        _log(ctx, question=question, answer=refusal, outcome="off_topic", model=draft.model, started=started)
        return

    used = [p for p in passages if p.number in set(draft.used_passages)]
    tail_lines = []
    if used:
        tail_lines.append(f"📄 _Chanzo: {format_citation(used, lang)}_")
    if draft.follow_up:
        tail_lines.append(ctx.pick("follow_up", q=draft.follow_up.rstrip("?") + "?"))
    body = draft.answer.strip()
    if prefix:
        body = f"{prefix} {body}"
    parts = _send_parts(ctx, body, "\n".join(tail_lines), quote=quote)
    _log(
        ctx, question=question, answer=draft.answer, outcome="answered" if used else "no_info", parts=parts, model=draft.model,
        sources=[{"chunk_id": p.chunk_id, "citation": p.citation} for p in used], started=started,
    )
    ctx.set_state("ai")


def _sessions(ctx: Ctx):  # noqa: ANN202
    from ..db import session_factory

    return session_factory()


def intro(ctx: Ctx) -> None:
    examples = ctx.rng.sample(C.V["ai_examples"], 2)
    ctx.say(OutText(ctx.pick("ai_intro", ex1=examples[0], ex2=examples[1])))
    ctx.set_state("ai")
