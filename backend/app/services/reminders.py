"""Weekly poll reminders — only for users who consented and did not say STOP.

Inside the 24-hour customer-service window a normal interactive message is
sent (free, and feels personal); outside it, the Meta-approved template.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..bot import copy as C
from ..bot.polls import active_poll, build_poll_message
from ..config import Settings
from ..db import utcnow
from ..db.models import Poll, PollVote, ReminderRun, User
from ..whatsapp.limits import clip
from ..whatsapp.transport import Transport, TransportError
from ..whatsapp.types import OutTemplate, Recipient

log = logging.getLogger("sauti.reminders")

SERVICE_WINDOW = timedelta(hours=23)  # a little under Meta's 24 h, to be safe


@dataclass(slots=True)
class ReminderReport:
    status: str
    run_key: str | None = None
    recipients: int = 0
    sent: int = 0
    failed: int = 0
    via_template: int = 0


def run_key_for(poll: Poll, now: datetime) -> str:
    local = now.astimezone(C.TZ)
    year, week, _ = local.isocalendar()
    return f"{year}-W{week:02d}:poll-{poll.id}"


def template_for(settings: Settings, poll: Poll, name: str | None) -> OutTemplate:
    question = clip(poll.question.replace("\n", " "), 200) or ""
    return OutTemplate(
        name=settings.reminder_template_name,
        language=settings.reminder_template_language,
        components=[
            {"type": "body", "parameters": [{"type": "text", "text": question}]},
            {"type": "button", "sub_type": "quick_reply", "index": "0", "parameters": [{"type": "payload", "payload": "poll:open"}]},
        ],
        preview=f"[template {settings.reminder_template_name}] Kura ya wiki: {question}",
    )


async def _recipients(session: AsyncSession, poll: Poll) -> list[User]:
    voted = exists().where(PollVote.poll_id == poll.id, PollVote.user_id == User.id)
    stmt = select(User).where(User.consent == "granted", User.reminders_opt_in.is_(True), ~voted).order_by(User.id)
    return list((await session.execute(stmt)).scalars().all())


async def send_weekly(settings: Settings, sessions: async_sessionmaker[AsyncSession], transport: Transport, *,
                      started_by: str = "scheduler", dry_run: bool = False, now: datetime | None = None,
                      force: bool = False) -> ReminderReport:
    from ..worker.runner import record_outbound

    now = now or utcnow()
    async with sessions() as session:
        poll = await active_poll(session)
        if poll is None:
            return ReminderReport(status="no_active_poll")
        users = await _recipients(session, poll)
        key = run_key_for(poll, now) + (f":manual-{int(now.timestamp())}" if force else "")
        if dry_run:
            return ReminderReport(status="dry_run", run_key=key, recipients=len(users))
        run = ReminderRun(run_key=key, poll_id=poll.id, started_by=started_by)
        session.add(run)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            return ReminderReport(status="already_sent", run_key=key)
        run_id = run.id

    report = ReminderReport(status="done", run_key=key, recipients=len(users))
    delay = 1.0 / max(settings.reminder_rate_per_second, 0.1)
    for user in users:
        recipient = Recipient(wa_id=user.wa_id, bsuid=user.bsuid, is_test=user.is_test)
        in_window = user.last_inbound_at is not None and now - user.last_inbound_at < SERVICE_WINDOW
        if in_window:
            body = C.pick("reminder_text", name_comma=C.name_comma(user.first_name()), question=poll.question)
            message = build_poll_message(poll, body)
        else:
            message = template_for(settings, poll, user.first_name())
            report.via_template += 1
        try:
            wamid = await transport.send(recipient, message)
            await record_outbound(sessions, user.id, message, wamid=wamid, reply_to=None)
            report.sent += 1
        except TransportError as exc:
            report.failed += 1
            log.warning("reminder to user %s failed: %s", user.id, exc)
            await record_outbound(sessions, user.id, message, wamid=None, reply_to=None, error={"code": exc.code, "message": str(exc)})
        await asyncio.sleep(delay)

    async with sessions() as session:
        run = await session.get(ReminderRun, run_id)
        if run:
            run.status, run.sent, run.failed, run.finished_at = "done", report.sent, report.failed, utcnow()
            await session.commit()
    log.info("weekly reminders %s: %s sent, %s failed (%s via template)", key, report.sent, report.failed, report.via_template)
    return report


def is_due(settings: Settings, now: datetime) -> bool:
    local = now.astimezone(C.TZ)
    return settings.reminders_enabled and local.weekday() == settings.reminder_weekday and local.hour >= settings.reminder_hour
