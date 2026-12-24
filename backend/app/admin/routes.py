"""Admin dashboard: documents, polls, answer review, curated answers, tracker, reminders."""

from __future__ import annotations

import asyncio
import csv
import io
import logging
import random
import statistics
from datetime import timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import delete, func, select, update

from ..ai.base import AIError
from ..bot.charts import sector_image
from ..bot.copy import TZ, local_now
from ..bot.polls import active_poll, tally
from ..bot.regions import AGE_GROUPS, REGIONS
from ..db import utcnow
from ..db.models import (
    AdminUser,
    AuditLog,
    Chunk,
    CuratedAnswer,
    Document,
    Metric,
    OutboundMessage,
    Poll,
    PollVote,
    QALog,
    ReminderRun,
    Sector,
    User,
)
from ..knowledge.index import to_blob
from ..knowledge.ingest import IngestError, create_document, embed_missing
from ..services.reminders import send_weekly
from .auth import (
    check_csrf,
    csrf_token,
    current_admin,
    hash_password,
    record_failure,
    throttle,
    verify_password,
)
from .templating import templates

log = logging.getLogger("sauti.admin")
router = APIRouter(prefix="/admin", include_in_schema=False)

MAX_UPLOAD = 40 * 1024 * 1024


# ---------------------------------------------------------------- helpers


def page(request: Request, name: str, admin: AdminUser | None, active: str, **ctx) -> HTMLResponse:  # noqa: ANN003
    flashes = request.session.pop("flash", [])
    rt = request.app.state.rt
    return templates.TemplateResponse(
        request, name,
        {"admin": admin, "active": active, "csrf": csrf_token(request), "flashes": flashes, "settings": rt.settings,
         "ai_name": rt.ai.name, **ctx},
    )


def flash(request: Request, text: str, kind: str = "ok") -> None:
    request.session.setdefault("flash", []).append([kind, text])


def back(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


async def audit(session, admin: AdminUser, action: str, entity: str, entity_id=None, **details) -> None:  # noqa: ANN001, ANN003
    session.add(AuditLog(actor=admin.username, action=action, entity=entity, entity_id=str(entity_id) if entity_id else None,
                         details=details or None))


def rt_of(request: Request):  # noqa: ANN201
    return request.app.state.rt


# ------------------------------------------------------------------ auth


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request) -> HTMLResponse:
    return page(request, "login.html", None, "login")


@router.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), csrf: str = Form("")) -> Response:
    check_csrf(request, csrf)
    ip = request.client.host if request.client else "?"
    throttle(ip)
    async with rt_of(request).sessions() as session:
        admin = (await session.execute(select(AdminUser).where(AdminUser.username == username.strip().lower()))).scalar_one_or_none()
        if admin is None or not admin.is_active or not verify_password(password, admin.password_hash):
            record_failure(ip)
            flash(request, "Jina la mtumiaji au nenosiri si sahihi.", "error")
            return back("/admin/login")
        admin.last_login_at = utcnow()
        await session.commit()
    request.session.clear()
    request.session["admin_id"] = admin.id
    return back("/admin")


@router.post("/logout")
async def logout(request: Request, csrf: str = Form("")) -> Response:
    check_csrf(request, csrf)
    request.session.clear()
    return back("/admin/login")


# ------------------------------------------------------------- dashboard


@router.get("", response_class=HTMLResponse)
async def dashboard(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    rt = rt_of(request)
    now = utcnow()
    week = now - timedelta(days=7)
    month_start = local_now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    async with rt.sessions() as s:
        real = User.is_test.is_(False)
        stats = {
            "users": (await s.execute(select(func.count(User.id)).where(real))).scalar_one(),
            "test_users": (await s.execute(select(func.count(User.id)).where(User.is_test.is_(True)))).scalar_one(),
            "new_week": (await s.execute(select(func.count(User.id)).where(real, User.created_at >= week))).scalar_one(),
            "consented": (await s.execute(select(func.count(User.id)).where(real, User.consent == "granted"))).scalar_one(),
            "reminders": (await s.execute(select(func.count(User.id)).where(real, User.reminders_opt_in.is_(True)))).scalar_one(),
            "questions_week": (await s.execute(select(func.count(QALog.id)).where(QALog.created_at >= week))).scalar_one(),
            "outbound_month": (await s.execute(select(func.count(OutboundMessage.id)).where(OutboundMessage.created_at >= month_start))).scalar_one(),
        }
        latencies = (await s.execute(select(Metric.value).where(Metric.name == "reply_seconds", Metric.created_at >= week)
                                     .order_by(Metric.id.desc()).limit(3000))).scalars().all()
        stats["median_reply"] = round(statistics.median(latencies), 1) if latencies else None
        outcomes = dict((await s.execute(select(QALog.outcome, func.count(QALog.id)).where(QALog.created_at >= week)
                                         .group_by(QALog.outcome))).all())
        regions = (await s.execute(select(User.region_code, func.count(User.id)).where(real).group_by(User.region_code)
                                   .order_by(func.count(User.id).desc()).limit(12))).all()
        ages = dict((await s.execute(select(User.age_group, func.count(User.id)).where(real).group_by(User.age_group))).all())
        poll = await active_poll(s)
        poll_votes = (await tally(s, poll))[1] if poll else 0
        knowledge = {
            "documents": (await s.execute(select(func.count(Document.id)).where(Document.status == "approved"))).scalar_one(),
            "pending": (await s.execute(select(func.count(Document.id)).where(Document.status == "pending"))).scalar_one(),
            "passages": len(rt.knowledge.passages),
            "embedded": sum(1 for p in rt.knowledge.passages if p.embedding is not None),
            "curated": len(rt.knowledge.curated),
        }
        unreviewed = (await s.execute(select(func.count(QALog.id)).where(QALog.review_status == "unreviewed"))).scalar_one()
    return page(request, "dashboard.html", admin, "dashboard", stats=stats, outcomes=outcomes, regions=regions, ages=ages,
                age_groups=AGE_GROUPS, poll=poll, poll_votes=poll_votes, knowledge=knowledge, unreviewed=unreviewed)


# -------------------------------------------------------------- documents


@router.get("/documents", response_class=HTMLResponse)
async def documents(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    async with rt_of(request).sessions() as s:
        docs = (await s.execute(select(Document).order_by(Document.created_at.desc()))).scalars().all()
        embedded = dict((await s.execute(select(Chunk.document_id, func.count(Chunk.id)).where(Chunk.embedding.is_not(None))
                                         .group_by(Chunk.document_id))).all())
    return page(request, "documents.html", admin, "documents", docs=docs, embedded=embedded)


@router.post("/documents")
async def upload_document(
    request: Request, admin: AdminUser = Depends(current_admin), csrf: str = Form(""), file: UploadFile = File(...),
    title: str = Form(...), short_title: str = Form(...), language: str = Form("sw"), page_offset: int = Form(0),
    source_url: str = Form(""), notes: str = Form(""),
) -> Response:
    check_csrf(request, csrf)
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        flash(request, "Faili ni kubwa mno (kikomo ni MB 40).", "error")
        return back("/admin/documents")
    async with rt_of(request).sessions() as s:
        try:
            doc = await create_document(s, data=data, filename=file.filename or "upload.txt", title=title, short_title=short_title,
                                        language=language, page_offset=page_offset, source_url=source_url or None,
                                        uploaded_by=admin.username)
            doc.notes = notes or None
            await audit(s, admin, "upload", "document", doc.id, title=title)
            await s.commit()
        except IngestError as exc:
            await s.rollback()
            flash(request, str(exc), "error")
            return back("/admin/documents")
    flash(request, f"“{title}” imepakiwa: vifungu {doc.chunk_count}. Kagua kisha uidhinishe ili Dira AI iitumie.")
    _embed_in_background(request)
    return back("/admin/documents")


def _embed_in_background(request: Request) -> None:
    rt = rt_of(request)
    if not getattr(rt.ai, "supports_embeddings", False):
        return

    async def job() -> None:
        try:
            async with rt.sessions() as s:
                n = await embed_missing(s, rt.ai)
                await s.commit()
            await rt.knowledge.refresh(rt.sessions, force=True)
            log.info("embedded %s passages", n)
        except (AIError, Exception) as exc:  # noqa: BLE001
            log.warning("background embedding failed: %s", exc)

    asyncio.create_task(job())


@router.post("/documents/{doc_id}/{action}")
async def document_action(request: Request, doc_id: int, action: str, admin: AdminUser = Depends(current_admin),
                          csrf: str = Form("")) -> Response:
    check_csrf(request, csrf)
    rt = rt_of(request)
    async with rt.sessions() as s:
        doc = await s.get(Document, doc_id)
        if doc is None:
            raise HTTPException(404)
        if action == "approve":
            doc.status, doc.approved_by, doc.approved_at = "approved", admin.username, utcnow()
        elif action in ("reject", "archive"):
            doc.status = "rejected" if action == "reject" else "archived"
        elif action == "restore":
            doc.status = "pending"
        elif action == "delete" and doc.status != "approved":
            await s.delete(doc)
        elif action != "embed":
            raise HTTPException(400)
        await audit(s, admin, action, "document", doc_id)
        await s.commit()
    await rt.knowledge.refresh(rt.sessions, force=True)
    if action in ("approve", "embed"):
        _embed_in_background(request)
    flash(request, {"approve": "Hati imeidhinishwa ✅ Dira AI itaitumia sasa.", "reject": "Hati imekataliwa.",
                    "archive": "Hati imehifadhiwa kando.", "restore": "Hati imerudishwa kwa ukaguzi.",
                    "delete": "Hati imefutwa.", "embed": "Embeddings zinaandaliwa…"}.get(action, "Sawa."))
    return back("/admin/documents")


# ------------------------------------------------------------------ polls


@router.get("/polls", response_class=HTMLResponse)
async def polls_page(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    async with rt_of(request).sessions() as s:
        rows = (await s.execute(select(Poll).order_by(Poll.created_at.desc()))).scalars().all()
        votes = dict((await s.execute(select(PollVote.poll_id, func.count(PollVote.id)).group_by(PollVote.poll_id))).all())
    return page(request, "polls.html", admin, "polls", polls=rows, votes=votes)


@router.post("/polls")
async def create_poll(request: Request, admin: AdminUser = Depends(current_admin), csrf: str = Form(""),
                      question: str = Form(...), options: str = Form(...)) -> Response:
    check_csrf(request, csrf)
    labels = [ln.strip() for ln in options.splitlines() if ln.strip()][:10]
    if len(labels) < 2 or not question.strip():
        flash(request, "Andika swali na angalau machaguo mawili (kila chaguo mstari wake).", "error")
        return back("/admin/polls")
    opts = [{"id": chr(ord("a") + i), "label": label[:60]} for i, label in enumerate(labels)]
    async with rt_of(request).sessions() as s:
        poll = Poll(question=question.strip()[:500], options=opts, status="draft", created_by=admin.username)
        s.add(poll)
        await s.flush()
        await audit(s, admin, "create", "poll", poll.id)
        await s.commit()
    flash(request, "Kura imehifadhiwa kama rasimu. Iidhinishe, kisha iwashe.")
    return back("/admin/polls")


@router.post("/polls/{poll_id}/{action}")
async def poll_action(request: Request, poll_id: int, action: str, admin: AdminUser = Depends(current_admin),
                      csrf: str = Form("")) -> Response:
    check_csrf(request, csrf)
    async with rt_of(request).sessions() as s:
        poll = await s.get(Poll, poll_id)
        if poll is None:
            raise HTTPException(404)
        if action == "approve" and poll.status == "draft":
            poll.status, poll.approved_by = "approved", admin.username
        elif action == "activate" and poll.status in ("approved", "closed"):
            await s.execute(update(Poll).where(Poll.status == "active").values(status="closed", closed_at=utcnow()))
            poll.status, poll.activated_at = "active", utcnow()
        elif action == "close" and poll.status == "active":
            poll.status, poll.closed_at = "closed", utcnow()
        elif action == "delete" and poll.status == "draft":
            await s.delete(poll)
        else:
            flash(request, "Hatua hiyo hairuhusiwi kwa hali ya kura hii.", "error")
            return back("/admin/polls")
        await audit(s, admin, action, "poll", poll_id)
        await s.commit()
    flash(request, {"approve": "Kura imeidhinishwa.", "activate": "Kura imewashwa — vijana wanaweza kupiga kura sasa 🗳️",
                    "close": "Kura imefungwa.", "delete": "Rasimu imefutwa."}[action])
    return back("/admin/polls")


async def _poll_breakdown(s, poll: Poll) -> dict:  # noqa: ANN001
    by_region = (await s.execute(select(PollVote.region_code, PollVote.option_id, func.count(PollVote.id))
                                 .where(PollVote.poll_id == poll.id).group_by(PollVote.region_code, PollVote.option_id))).all()
    by_age = (await s.execute(select(PollVote.age_group, PollVote.option_id, func.count(PollVote.id))
                              .where(PollVote.poll_id == poll.id).group_by(PollVote.age_group, PollVote.option_id))).all()
    totals, total = await tally(s, poll)
    regions: dict[str | None, dict[str, int]] = {}
    for region, opt, n in by_region:
        regions.setdefault(region, {})[opt] = n
    ages: dict[str | None, dict[str, int]] = {}
    for age, opt, n in by_age:
        ages.setdefault(age, {})[opt] = n
    return {"totals": totals, "total": total,
            "regions": sorted(regions.items(), key=lambda kv: -sum(kv[1].values())),
            "ages": sorted(ages.items(), key=lambda kv: list(AGE_GROUPS).index(kv[0]) if kv[0] in AGE_GROUPS else 99)}


@router.get("/polls/{poll_id}", response_class=HTMLResponse)
async def poll_results(request: Request, poll_id: int, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    async with rt_of(request).sessions() as s:
        poll = await s.get(Poll, poll_id)
        if poll is None:
            raise HTTPException(404)
        data = await _poll_breakdown(s, poll)
    return page(request, "poll_results.html", admin, "polls", poll=poll, min_votes=rt_of(request).settings.poll_min_regional_votes, **data)


@router.get("/polls/{poll_id}/export.csv")
async def poll_export(request: Request, poll_id: int, admin: AdminUser = Depends(current_admin)) -> Response:
    async with rt_of(request).sessions() as s:
        poll = await s.get(Poll, poll_id)
        if poll is None:
            raise HTTPException(404)
        data = await _poll_breakdown(s, poll)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["mkoa"] + [o["label"] for o in poll.options] + ["jumla"])
    for region, counts in data["regions"]:
        w.writerow([REGIONS[region].name if region in REGIONS else "Haijulikani"] + [counts.get(o["id"], 0) for o in poll.options]
                   + [sum(counts.values())])
    return Response(buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="kura-{poll_id}-mikoa.csv"'})


# --------------------------------------------------------- answer review


@router.get("/answers", response_class=HTMLResponse)
async def answers(request: Request, admin: AdminUser = Depends(current_admin), outcome: str = "", review: str = "unreviewed",
                  sample: int = 0) -> HTMLResponse:
    async with rt_of(request).sessions() as s:
        stmt = select(QALog)
        if outcome:
            stmt = stmt.where(QALog.outcome == outcome)
        if review:
            stmt = stmt.where(QALog.review_status == review)
        rows = list((await s.execute(stmt.order_by(QALog.created_at.desc()).limit(400 if sample else 60))).scalars().all())
    if sample and rows:
        rows = random.sample(rows, min(20, len(rows)))
    return page(request, "answers.html", admin, "answers", rows=rows, outcome=outcome, review=review, sample=sample)


@router.post("/answers/{qa_id}/review")
async def review_answer(request: Request, qa_id: int, admin: AdminUser = Depends(current_admin), csrf: str = Form(""),
                        verdict: str = Form(...), note: str = Form(""), corrected: str = Form("")) -> Response:
    check_csrf(request, csrf)
    rt = rt_of(request)
    async with rt.sessions() as s:
        qa = await s.get(QALog, qa_id)
        if qa is None:
            raise HTTPException(404)
        qa.review_status = {"good": "good", "flag": "flagged", "correct": "corrected"}.get(verdict, "unreviewed")
        qa.review_note, qa.reviewed_by, qa.reviewed_at = note or None, admin.username, utcnow()
        if verdict in ("correct", "promote"):
            answer_text = corrected.strip() or qa.answer
            curated = CuratedAnswer(question=qa.question, answer=answer_text, created_by=admin.username,
                                    source_note=", ".join(src.get("citation", "") for src in qa.sources if src.get("citation")) or None)
            await _embed_curated(rt, curated)
            s.add(curated)
            if verdict == "promote":
                qa.review_status = "good"
        await audit(s, admin, f"review:{verdict}", "qa", qa_id)
        await s.commit()
    await rt.knowledge.refresh(rt.sessions, force=True)
    flash(request, "Asante — ukaguzi umehifadhiwa." + (" Jibu limeongezwa kwenye majibu yaliyoidhinishwa." if verdict in ("correct", "promote") else ""))
    return back(str(request.headers.get("referer") or "/admin/answers"))


async def _embed_curated(rt, curated: CuratedAnswer) -> None:  # noqa: ANN001
    if getattr(rt.ai, "supports_embeddings", False):
        try:
            curated.embedding = to_blob((await rt.ai.embed([curated.question]))[0])
        except (AIError, NotImplementedError) as exc:
            log.warning("curated embedding failed: %s", exc)


# ------------------------------------------------------- curated answers


@router.get("/curated", response_class=HTMLResponse)
async def curated(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    async with rt_of(request).sessions() as s:
        rows = (await s.execute(select(CuratedAnswer).order_by(CuratedAnswer.status, CuratedAnswer.updated_at.desc()))).scalars().all()
    return page(request, "curated.html", admin, "curated", rows=rows)


@router.post("/curated")
async def create_curated(request: Request, admin: AdminUser = Depends(current_admin), csrf: str = Form(""), question: str = Form(...),
                         answer: str = Form(...), source_note: str = Form("")) -> Response:
    check_csrf(request, csrf)
    rt = rt_of(request)
    async with rt.sessions() as s:
        row = CuratedAnswer(question=question.strip(), answer=answer.strip(), source_note=source_note.strip() or None,
                            created_by=admin.username)
        await _embed_curated(rt, row)
        s.add(row)
        await s.flush()
        await audit(s, admin, "create", "curated", row.id)
        await s.commit()
    await rt.knowledge.refresh(rt.sessions, force=True)
    flash(request, "Jibu limeidhinishwa ✅ Litatumika maswali yanayofanana yakiulizwa.")
    return back("/admin/curated")


@router.post("/curated/{row_id}/{action}")
async def curated_action(request: Request, row_id: int, action: str, admin: AdminUser = Depends(current_admin),
                         csrf: str = Form("")) -> Response:
    check_csrf(request, csrf)
    rt = rt_of(request)
    async with rt.sessions() as s:
        row = await s.get(CuratedAnswer, row_id)
        if row is None or action not in ("archive", "restore"):
            raise HTTPException(404)
        row.status = "archived" if action == "archive" else "approved"
        await audit(s, admin, action, "curated", row_id)
        await s.commit()
    await rt.knowledge.refresh(rt.sessions, force=True)
    return back("/admin/curated")


# --------------------------------------------------------------- tracker


@router.get("/tracker", response_class=HTMLResponse)
async def tracker_page(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    rt = rt_of(request)
    async with rt.sessions() as s:
        sectors = (await s.execute(select(Sector).order_by(Sector.sort_order, Sector.id))).scalars().all()
    previews = {}
    for sec in sectors:
        path = sector_image(sec, rt.settings.media_dir)
        previews[sec.slug] = "/media/" + path.relative_to(rt.settings.media_dir).as_posix()
    return page(request, "tracker.html", admin, "tracker", sectors=sectors, previews=previews)


@router.post("/tracker/{slug}")
async def update_sector(request: Request, slug: str, admin: AdminUser = Depends(current_admin), csrf: str = Form(""),
                        name: str = Form(...), emoji: str = Form("📈"), summary: str = Form(...), figures: str = Form(""),
                        source_note: str = Form(""), is_active: str = Form(""), chart: UploadFile | None = File(None),
                        remove_chart: str = Form("")) -> Response:
    check_csrf(request, csrf)
    rt = rt_of(request)
    parsed = []
    for line in figures.splitlines():
        bits = [b.strip() for b in line.split("|")]
        if len(bits) >= 2 and bits[0]:
            parsed.append({"value": bits[0][:24], "label": bits[1][:90], "source": bits[2][:60] if len(bits) > 2 else ""})
    async with rt.sessions() as s:
        sec = (await s.execute(select(Sector).where(Sector.slug == slug))).scalar_one_or_none()
        if sec is None:
            raise HTTPException(404)
        sec.name, sec.emoji, sec.summary = name.strip()[:80], (emoji.strip() or "📈")[:8], summary.strip()
        sec.figures, sec.source_note, sec.is_active = parsed[:4], source_note.strip() or None, bool(is_active)
        if remove_chart:
            sec.chart_path = None
        if chart is not None and chart.filename:
            data = await chart.read(8 * 1024 * 1024 + 1)
            suffix = Path(chart.filename).suffix.lower()
            if suffix not in (".png", ".jpg", ".jpeg") or len(data) > 8 * 1024 * 1024:
                flash(request, "Mchoro uwe PNG au JPG, chini ya MB 8.", "error")
                return back("/admin/tracker")
            target = rt.settings.media_dir / "charts" / f"{slug}-{utcnow().strftime('%Y%m%d%H%M%S')}{suffix}"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            sec.chart_path = target.relative_to(rt.settings.media_dir).as_posix()
        await audit(s, admin, "update", "sector", slug)
        await s.commit()
    flash(request, f"Sekta “{name}” imesasishwa.")
    return back("/admin/tracker")


# ------------------------------------------------------------- reminders


@router.get("/reminders", response_class=HTMLResponse)
async def reminders_page(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    rt = rt_of(request)
    preview = await send_weekly(rt.settings, rt.sessions, rt.transport, dry_run=True)
    async with rt.sessions() as s:
        runs = (await s.execute(select(ReminderRun).order_by(ReminderRun.started_at.desc()).limit(20))).scalars().all()
    weekdays = ["Jumatatu", "Jumanne", "Jumatano", "Alhamisi", "Ijumaa", "Jumamosi", "Jumapili"]
    return page(request, "reminders.html", admin, "reminders", preview=preview, runs=runs,
                weekday=weekdays[rt.settings.reminder_weekday % 7])


@router.post("/reminders/send")
async def reminders_send(request: Request, admin: AdminUser = Depends(current_admin), csrf: str = Form("")) -> Response:
    check_csrf(request, csrf)
    rt = rt_of(request)

    async def job() -> None:
        report = await send_weekly(rt.settings, rt.sessions, rt.transport, started_by=admin.username, force=True)
        log.info("manual reminders by %s: %s", admin.username, report)

    asyncio.create_task(job())
    flash(request, "Vikumbusho vinatumwa sasa hivi 🔔 Onyesha upya ukurasa kuona matokeo.")
    return back("/admin/reminders")


# ----------------------------------------------------------------- audit


@router.get("/audit", response_class=HTMLResponse)
async def audit_page(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    async with rt_of(request).sessions() as s:
        rows = (await s.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(200))).scalars().all()
    return page(request, "audit.html", admin, "audit", rows=rows)


# --------------------------------------------------------------- bootstrap


async def ensure_admin(sessions, username: str | None, password: str | None) -> None:  # noqa: ANN001
    """Create the first admin from ADMIN_USERNAME / ADMIN_PASSWORD if none exists."""
    if not username or not password:
        return
    async with sessions() as s:
        if (await s.execute(select(func.count(AdminUser.id)))).scalar_one():
            return
        s.add(AdminUser(username=username.strip().lower(), password_hash=hash_password(password), role="admin"))
        await s.commit()
        log.info("created admin user %s", username)


__all__ = ["delete", "ensure_admin", "router", "TZ"]
