"""Numbers behind the admin dashboard (Muhtasari) and the notification bell.

Everything is computed with portable SQL (SQLite and PostgreSQL) and scoped to one
period window, so every tile, chart and list on the page agrees with the others.
"""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import and_, case, func, or_, select

from ..bot.copy import local_now
from ..bot.polls import active_poll, tally
from ..bot.regions import AGE_GROUPS, region_name
from ..db.models import (
    AuditLog,
    Chunk,
    CuratedAnswer,
    Document,
    InboundMessage,
    Metric,
    OutboundMessage,
    QALog,
    User,
)

MONTHS = ["Januari", "Februari", "Machi", "Aprili", "Mei", "Juni", "Julai", "Agosti", "Septemba", "Oktoba", "Novemba",
          "Desemba"]
MONTHS_SHORT = ["Jan", "Feb", "Mac", "Apr", "Mei", "Jun", "Jul", "Ago", "Sep", "Okt", "Nov", "Des"]
WEEKDAYS = ["Jumatatu", "Jumanne", "Jumatano", "Alhamisi", "Ijumaa", "Jumamosi", "Jumapili"]
PERIODS = (7, 30)
# The workplan: from 1 Oct 2026 Meta charges for replies beyond 1,000 a month.
MONTHLY_FREE_REPLIES = 1000

AUDIT_PHRASES = {
    ("upload", "document"): "alipakia hati", ("approve", "document"): "aliidhinisha hati",
    ("reject", "document"): "alikataa hati", ("archive", "document"): "aliweka kando hati",
    ("restore", "document"): "alirudisha hati kwa ukaguzi", ("delete", "document"): "alifuta hati",
    ("embed", "document"): "aliandaa embeddings za hati", ("create", "poll"): "aliunda kura",
    ("approve", "poll"): "aliidhinisha kura", ("activate", "poll"): "aliwasha kura", ("close", "poll"): "alifunga kura",
    ("delete", "poll"): "alifuta rasimu ya kura", ("review:good", "qa"): "alikagua jibu na kulipa alama nzuri",
    ("review:promote", "qa"): "aligeuza jibu kuwa jibu rasmi", ("review:correct", "qa"): "alisahihisha jibu",
    ("review:flag", "qa"): "aliripoti jibu", ("create", "curated"): "aliongeza jibu rasmi",
    ("archive", "curated"): "aliweka kando jibu rasmi", ("restore", "curated"): "alirudisha jibu rasmi",
    ("update", "sector"): "alisasisha sekta ya Dira Tracker",
}
ENTITY_NAMES = {"document": "hati", "poll": "kura", "qa": "jibu", "curated": "jibu rasmi", "sector": "sekta"}


def audit_phrase(action: str, entity: str) -> str:
    return AUDIT_PHRASES.get((action, entity)) or f"{action} · {ENTITY_NAMES.get(entity, entity)}"


def audit_target(entity: str, entity_id: str | None, details: dict | None) -> str:
    if details and details.get("title"):
        return f"“{details['title']}”"
    if entity == "sector" and entity_id:
        return entity_id.replace("-", " ").title()
    return f"#{entity_id}" if entity_id else ""


def date_label(dt: datetime, *, weekday: bool = False) -> str:
    text = f"{dt.day} {MONTHS[dt.month - 1]} {dt.year}"
    return f"{WEEKDAYS[dt.weekday()]}, {text}" if weekday else text


def time_ago(dt: datetime | None, now: datetime | None = None) -> str:
    if dt is None:
        return ""
    seconds = ((now or local_now()) - dt).total_seconds()
    if seconds < 60:
        return "sasa hivi"
    minutes, hours, days = int(seconds // 60), int(seconds // 3600), int(seconds // 86400)
    if minutes < 60:
        return "dakika moja iliyopita" if minutes == 1 else f"dakika {minutes} zilizopita"
    if hours < 24:
        return "saa moja iliyopita" if hours == 1 else f"saa {hours} zilizopita"
    if days == 1:
        return "jana"
    if days < 7:
        return f"siku {days} zilizopita"
    local = dt.astimezone(local_now().tzinfo)
    return f"{local.day} {MONTHS_SHORT[local.month - 1]}"


def initials(name: str | None) -> str:
    words = [w for w in (name or "").replace("_", " ").split() if w[:1].isalnum()]
    return ("".join(w[0] for w in words[:2]) or "M").upper()


def delta(cur: float | None, prev: float | None, *, up_is_good: bool = True) -> dict | None:
    """Signed change against the previous period, coloured by direction x whether up is good."""
    if cur is None or prev is None:
        return None
    if prev == 0:
        return {"kind": "flat", "dir": "flat", "text": "0%"} if cur == 0 else {"kind": "new", "dir": "up", "text": "mpya"}
    pct = round((cur - prev) / prev * 100)
    if pct == 0:
        return {"kind": "flat", "dir": "flat", "text": "0%"}
    direction = "up" if pct > 0 else "down"
    good = (direction == "up") == up_is_good
    return {"kind": "good" if good else "bad", "dir": direction, "text": f"{abs(pct)}%"}


# ---------------------------------------------------------------- the window


@dataclass
class Window:
    days: int
    now: datetime
    today: datetime
    start: datetime
    prev_start: datetime
    buckets: list[tuple[datetime, datetime, str]]

    @property
    def label(self) -> str:
        return f"Siku {self.days} zilizopita"

    @property
    def prev_label(self) -> str:
        return f"siku {self.days} zilizotangulia"

    @property
    def range_label(self) -> str:
        a, b = self.start, self.today
        if (a.year, a.month) == (b.year, b.month):
            return f"{a.day}–{b.day} {MONTHS_SHORT[b.month - 1]}"
        return f"{a.day} {MONTHS_SHORT[a.month - 1]} – {b.day} {MONTHS_SHORT[b.month - 1]}"


def make_window(days: int, now: datetime | None = None) -> Window:
    now = now or local_now()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=days - 1)
    size = 1 if days <= 7 else 5
    buckets: list[tuple[datetime, datetime, str]] = []
    cur = start
    while cur <= today:
        nxt = cur + timedelta(days=size)
        last = min(nxt - timedelta(days=1), today)
        if size == 1:
            label = "Leo" if cur == today else f"{cur.day} {MONTHS_SHORT[cur.month - 1]}"
        elif cur.month == last.month:
            label = f"{cur.day}–{last.day} {MONTHS_SHORT[last.month - 1]}"
        else:
            label = f"{cur.day} {MONTHS_SHORT[cur.month - 1]}–{last.day} {MONTHS_SHORT[last.month - 1]}"
        buckets.append((cur, nxt, label))
        cur = nxt
    return Window(days, now, today, start, start - timedelta(days=days), buckets)


# ------------------------------------------------------------------ queries


async def _one(s, stmt) -> int:  # noqa: ANN001
    return int((await s.execute(stmt)).scalar_one() or 0)


def _bucket_cols(col, buckets) -> list:  # noqa: ANN001
    return [func.coalesce(func.sum(case((and_(col >= a, col < b), 1), else_=0)), 0) for a, b, _ in buckets]


def nice_ticks(top: int) -> tuple[int, list[int]]:
    """A clean axis maximum and its ticks (0 / 5 / 10 …) for counts up to `top`."""
    top = max(top, 1)
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 50000, 100000):
        if top / step <= 4:
            break
    ceiling = -(-top // step) * step
    return ceiling, list(range(0, ceiling + 1, step))


def compact(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}".rstrip("0").rstrip(".") + "M"
    if n >= 10_000:
        return f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "K"
    return f"{n:,}"


async def nav_state(sessions) -> dict:  # noqa: ANN001
    """Counts for the notification bell and the sidebar badges (every admin page)."""
    async with sessions() as s:
        unreviewed = await _one(s, select(func.count(QALog.id)).where(QALog.review_status == "unreviewed"))
        flagged = await _one(s, select(func.count(QALog.id)).where(QALog.review_status == "flagged"))
        docs_pending = await _one(s, select(func.count(Document.id)).where(Document.status == "pending"))
    items = []
    if unreviewed:
        items.append({"n": unreviewed, "icon": "review", "href": "/admin/answers",
                      "title": "Majibu hayajakaguliwa", "sub": "Kagua ubora wa majibu ya Dira AI"})
    if flagged:
        items.append({"n": flagged, "icon": "flag", "href": "/admin/answers?review=flagged",
                      "title": "Majibu yaliyoripotiwa", "sub": "Yasahihishe au yageuze kuwa majibu rasmi"})
    if docs_pending:
        items.append({"n": docs_pending, "icon": "documents", "href": "/admin/documents",
                      "title": "Nyaraka zinasubiri idhini", "sub": "Dira AI haizitumii hadi ziidhinishwe"})
    return {"unreviewed": unreviewed, "flagged": flagged, "docs_pending": docs_pending, "items": items,
            "total": sum(i["n"] for i in items)}


async def build_dashboard(rt, *, days: int = 7, include_test: bool | None = None) -> dict:  # noqa: ANN001, C901, PLR0915
    days = days if days in PERIODS else 7
    w = make_window(days)
    month_start = w.today.replace(day=1)
    async with rt.sessions() as s:
        real_users = await _one(s, select(func.count(User.id)).where(User.is_test.is_(False)))
        auto_test = include_test is None and real_users == 0
        include = bool(include_test) or auto_test
        only_real = [] if include else [User.is_test.is_(False)]

        def inbound(*cols):  # noqa: ANN002, ANN202
            stmt = select(*cols).select_from(InboundMessage)
            if not include:
                stmt = stmt.join(User, User.id == InboundMessage.user_id).where(User.is_test.is_(False))
            return stmt

        def scoped(model, *cols, real: bool = False):  # noqa: ANN001, ANN002, ANN202
            stmt = select(*cols).select_from(model)
            if real or not include:
                stmt = stmt.outerjoin(User, User.id == model.user_id).where(or_(User.id.is_(None), User.is_test.is_(False)))
            return stmt

        # --- people
        users = {
            "total": await _one(s, select(func.count(User.id)).where(*only_real)),
            "new": await _one(s, select(func.count(User.id)).where(User.created_at >= w.start, *only_real)),
            "new_prev": await _one(s, select(func.count(User.id)).where(User.created_at >= w.prev_start,
                                                                         User.created_at < w.start, *only_real)),
            "test": await _one(s, select(func.count(User.id)).where(User.is_test.is_(True))),
            "consented": await _one(s, select(func.count(User.id)).where(User.consent == "granted", *only_real)),
            "reminders": await _one(s, select(func.count(User.id)).where(User.reminders_opt_in.is_(True), *only_real)),
            "active_today": await _one(s, select(func.count(User.id)).where(User.last_inbound_at >= w.today, *only_real)),
        }
        users["delta"] = delta(users["new"], users["new_prev"])

        # --- messages and questions
        msgs = await _one(s, inbound(func.count(InboundMessage.id)).where(InboundMessage.received_at >= w.start))
        msgs_prev = await _one(s, inbound(func.count(InboundMessage.id)).where(
            InboundMessage.received_at >= w.prev_start, InboundMessage.received_at < w.start))
        active_users = await _one(s, inbound(func.count(func.distinct(InboundMessage.user_id))).where(
            InboundMessage.received_at >= w.start))
        questions = await _one(s, scoped(QALog, func.count(QALog.id)).where(QALog.created_at >= w.start))
        questions_prev = await _one(s, scoped(QALog, func.count(QALog.id)).where(
            QALog.created_at >= w.prev_start, QALog.created_at < w.start))
        outbound = await _one(s, scoped(OutboundMessage, func.count(OutboundMessage.id)).where(
            OutboundMessage.created_at >= w.start))
        failed = await _one(s, scoped(OutboundMessage, func.count(OutboundMessage.id)).where(
            OutboundMessage.created_at >= w.start, OutboundMessage.status == "failed"))
        outbound_month = await _one(s, scoped(OutboundMessage, func.count(OutboundMessage.id), real=True).where(
            OutboundMessage.created_at >= month_start))
        outcomes = dict((await s.execute(scoped(QALog, QALog.outcome, func.count(QALog.id)).where(
            QALog.created_at >= w.start).group_by(QALog.outcome))).all())
        msg_series = list((await s.execute(inbound(*_bucket_cols(InboundMessage.received_at, w.buckets)).where(
            InboundMessage.received_at >= w.start))).one())
        q_series = list((await s.execute(scoped(QALog, *_bucket_cols(QALog.created_at, w.buckets)).where(
            QALog.created_at >= w.start))).one())

        async def median_reply(a: datetime, b: datetime | None = None) -> float | None:
            stmt = select(Metric.value).where(Metric.name == "reply_seconds", Metric.created_at >= a)
            if b is not None:
                stmt = stmt.where(Metric.created_at < b)
            values = (await s.execute(stmt.order_by(Metric.id.desc()).limit(5000))).scalars().all()
            return round(statistics.median(values), 1) if values else None

        reply_now, reply_prev = await median_reply(w.start), await median_reply(w.prev_start, w.start)

        # --- what Dira AI leaned on
        source_rows = (await s.execute(scoped(QALog, QALog.outcome, QALog.sources).where(
            QALog.created_at >= w.start, QALog.outcome.in_(("answered", "curated")))
            .order_by(QALog.id.desc()).limit(3000))).all()
        cited: Counter = Counter()
        curated_used: Counter = Counter()
        for outcome, sources in source_rows:
            for src in sources or []:
                if not isinstance(src, dict):
                    continue
                if outcome == "curated" and src.get("curated_id"):
                    curated_used[src["curated_id"]] += 1
                elif src.get("citation"):
                    cited[(src.get("chunk_id"), src["citation"])] += 1
        top_cited = cited.most_common(3)
        chunk_ids = [cid for (cid, _), _ in top_cited if cid]
        chunk_info = {}
        if chunk_ids:
            chunk_info = {cid: (heading, title) for cid, heading, title in (await s.execute(
                select(Chunk.id, Chunk.heading, Document.title).join(Document, Document.id == Chunk.document_id)
                .where(Chunk.id.in_(chunk_ids)))).all()}
        top_sources = []
        for (cid, citation), n in top_cited:
            heading, title = chunk_info.get(cid, (None, None))
            top_sources.append({"name": heading or citation, "sub": citation if heading else (title or "Hati rasmi"), "n": n})
        top_curated = []
        if curated_used:
            rows = {c.id: c for c in (await s.execute(select(CuratedAnswer).where(
                CuratedAnswer.id.in_(list(curated_used))))).scalars()}
            for cid, n in curated_used.most_common(3):
                if cid in rows:
                    top_curated.append({"name": rows[cid].question, "sub": rows[cid].source_note or "Jibu rasmi", "n": n})

        # --- activity feed
        feed: list[dict] = []
        qa_stmt = (select(QALog.id, QALog.question, QALog.created_at, QALog.channel, User.display_name, User.region_code)
                   .outerjoin(User, User.id == QALog.user_id).order_by(QALog.created_at.desc()).limit(6))
        if not include:
            qa_stmt = qa_stmt.where(or_(User.id.is_(None), User.is_test.is_(False)))
        for qa_id, question, when, channel, name, region in (await s.execute(qa_stmt)).all():
            first = "Mgeni wa tovuti" if channel == "web" else (name or "Mgeni").split()[0]
            place = region_name(region)
            feed.append({"kind": "user", "initials": initials(name), "who": first + (f" ({place})" if place else ""),
                         "what": "aliuliza Dira AI:", "detail": f"“{question[:110]}”", "when": when,
                         "href": f"/admin/answers?review=#qa-{qa_id}"})
        for name, region, when in (await s.execute(select(User.display_name, User.region_code, User.created_at)
                                                   .where(*only_real).order_by(User.created_at.desc()).limit(6))).all():
            place = region_name(region)
            feed.append({"kind": "join", "initials": initials(name), "who": (name or "Mgeni").split()[0],
                         "what": "alijiunga na Sauti 2050", "detail": f"· {place}" if place else "", "when": when,
                         "href": None})
        for row in (await s.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(6))).scalars():
            feed.append({"kind": "admin", "initials": initials(row.actor), "who": row.actor,
                         "what": audit_phrase(row.action, row.entity),
                         "detail": audit_target(row.entity, row.entity_id, row.details), "when": row.created_at,
                         "href": "/admin/audit"})
        feed.sort(key=lambda e: e["when"], reverse=True)
        feed = feed[:5]

        # --- audience
        region_rows = (await s.execute(select(User.region_code, func.count(User.id)).where(*only_real)
                                       .group_by(User.region_code).order_by(func.count(User.id).desc()))).all()
        age_rows = dict((await s.execute(select(User.age_group, func.count(User.id)).where(*only_real)
                                         .group_by(User.age_group))).all())

        # --- poll and library
        poll = await active_poll(s)
        poll_counts, poll_total = (await tally(s, poll)) if poll else ({}, 0)
        docs_ok = await _one(s, select(func.count(Document.id)).where(Document.status == "approved"))
        docs_pending = await _one(s, select(func.count(Document.id)).where(Document.status == "pending"))

    # ----------------------------------------------------------- shaping
    answered = outcomes.get("answered", 0) + outcomes.get("curated", 0)
    traffic = {
        "inbound": msgs, "delta": delta(msgs, msgs_prev), "active_users": active_users, "outbound": outbound,
        "questions": questions, "q_delta": delta(questions, questions_prev),
        "answer_rate": f"{round(answered / questions * 100)}%" if questions else "—",
    }
    if msgs == 0 and msgs_prev == 0:
        traffic["summary"] = f"Hakuna ujumbe ulioingia katika {w.label.lower()} wala {w.prev_label}."
    else:
        traffic["summary"] = (f"Ujumbe ulioingia: {msgs:,} (kutoka {msgs_prev:,}); maswali ya Dira AI: {questions:,} "
                              f"(kutoka {questions_prev:,}), ukilinganisha na {w.prev_label}.")

    ceiling, ticks = nice_ticks(max([*msg_series, *q_series, 1]))
    peak = max(range(len(msg_series)), key=lambda i: (msg_series[i], i)) if any(msg_series) else None
    chart = {"ceiling": ceiling, "ticks": [{"v": compact(t), "pct": t / ceiling * 100} for t in ticks], "cols": []}
    n = len(w.buckets)
    for i, ((_, _, label), m, q) in enumerate(zip(w.buckets, msg_series, q_series, strict=True)):
        chart["cols"].append({
            "label": label, "messages": int(m), "questions": int(q), "x": (i + 0.5) / n * 100,
            "m_pct": m / ceiling * 100, "q_pct": q / ceiling * 100,
            "show_m": m > 0 and i in (peak, n - 1), "show_q": i == n - 1,
        })
    chart["line"] = " ".join(f"{c['x']:.2f},{100 - c['q_pct']:.2f}" for c in chart["cols"])

    parts_def = [("answered", "Yamejibiwa", "c-green", outcomes.get("answered", 0)),
                 ("curated", "Majibu rasmi", "c-blue", outcomes.get("curated", 0)),
                 ("no_info", "Hakuna taarifa", "c-yellow", outcomes.get("no_info", 0)),
                 ("other", "Nje ya mada na mengine", "c-black",
                  sum(outcomes.get(k, 0) for k in ("off_topic", "refused", "error")))]
    total_q = sum(p[3] for p in parts_def)
    status = {"total": total_q, "parts": [
        {"key": k, "label": label, "cls": cls, "n": v, "pct": round(v / total_q * 100) if total_q else 0}
        for k, label, cls, v in parts_def]}

    top_regions = [(region_name(code) or "Haijulikani", cnt) for code, cnt in region_rows[:6]]
    others = sum(cnt for _, cnt in region_rows[6:])
    if others:
        top_regions.append(("Mikoa mingine", others))
    region_max = max([cnt for _, cnt in top_regions] or [1])
    ages = [(label, age_rows.get(code, 0)) for code, label in AGE_GROUPS.items()] + [("Haijulikani", age_rows.get(None, 0))]
    age_max = max([cnt for _, cnt in ages] or [1]) or 1

    settings = rt.settings
    ai_name = rt.ai.name
    queue_kind = type(rt.queue).__name__
    system = {
        "live": settings.whatsapp_mode == "meta" and ai_name != "local",
        "rows": [
            {"icon": "phone", "k": "WhatsApp", "ok": settings.whatsapp_mode == "meta",
             "v": "Meta Cloud API" if settings.whatsapp_mode == "meta" else "Simulator · inasubiri Meta API"},
            {"icon": "ai", "k": "Dira AI",
             "ok": ai_name != "local",
             "v": {"openai": f"OpenAI · {settings.openai_model}", "http": "Moduli ya AI (HTTP)"}.get(
                 ai_name, "Ya ndani · inasubiri API ya AI")},
            {"icon": "database", "k": "Hifadhidata", "ok": True,
             "v": "SQLite" if settings.database_url.startswith("sqlite") else "PostgreSQL"},
            {"icon": "queue", "k": "Foleni", "ok": True,
             "v": "Redis" if queue_kind.startswith("Redis") else "Ndani ya programu (bila Redis)"},
        ],
        "month_out": outbound_month, "month_cap": MONTHLY_FREE_REPLIES,
        "month_pct": min(100, outbound_month / MONTHLY_FREE_REPLIES * 100),
        "month_label": MONTHS[w.today.month - 1],
    }

    return {
        "days": days, "include_test": include, "auto_test": auto_test, "real_users": real_users,
        "test_qs": "" if include_test is None else f"&majaribio={1 if include_test else 0}",
        "period_label": w.label, "prev_label": w.prev_label, "range_label": w.range_label,
        "today_label": date_label(w.now, weekday=True),
        "users": users, "traffic": traffic, "chart": chart, "status": status,
        "questions": {"n": questions, "delta": delta(questions, questions_prev)},
        "reply": {"now": reply_now, "delta": delta(reply_now, reply_prev, up_is_good=False)},
        "failed": failed, "top_sources": top_sources, "top_curated": top_curated, "feed": feed,
        "regions": top_regions, "region_max": region_max, "ages": ages, "age_max": age_max,
        "poll": poll, "poll_counts": poll_counts, "poll_total": poll_total,
        "library": {"documents": docs_ok, "pending": docs_pending, "passages": len(rt.knowledge.passages),
                    "embedded": sum(1 for p in rt.knowledge.passages if p.embedding is not None),
                    "curated": len(rt.knowledge.curated)},
        "system": system,
    }
