"""The worker: answers each conversation with human timing.

For every batch of pending messages from one user:
1. pause briefly, as if reading (more messages that arrive meanwhile join the batch);
2. mark the newest message read (blue ✓✓) and show "typing…";
3. let the engine write the reply while "typing…" stays on (refreshed every 20 s);
4. send each message after a typing time that matches its length — a long
   answer arrives as two messages with a short breath and fresh "typing…" between.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..bot import copy as C
from ..bot.engine import Engine, Plan
from ..bot.humanize import TYPING_REFRESH_EVERY, Humanizer
from ..config import Settings
from ..db import utcnow
from ..db.models import (
    InboundMessage,
    Metric,
    OutboundMessage,
    PollVote,
    QALog,
    SimEvent,
    User,
)
from ..whatsapp.transport import Transport, TransportError
from ..whatsapp.types import OutMessage, OutText, Recipient, out_kind, out_preview
from .queue import JobQueue, UserLocks, held

log = logging.getLogger("sauti.worker")

STUCK_AFTER = timedelta(minutes=5)


def recipient_for(user: User) -> Recipient:
    return Recipient(wa_id=user.wa_id, bsuid=user.bsuid, is_test=user.is_test)


async def record_outbound(sessions: async_sessionmaker[AsyncSession], user_id: int | None, message: OutMessage, *,
                          wamid: str | None, reply_to: str | None, error: dict | None = None) -> None:
    try:
        await _record_outbound(sessions, user_id, message, wamid=wamid, reply_to=reply_to, error=error)
    except IntegrityError:  # the user deleted their data while we were replying
        log.info("outbound for user %s not recorded (user no longer exists)", user_id)


async def _record_outbound(sessions: async_sessionmaker[AsyncSession], user_id: int | None, message: OutMessage, *,
                           wamid: str | None, reply_to: str | None, error: dict | None = None) -> None:
    async with sessions() as session:
        session.add(
            OutboundMessage(
                user_id=user_id, wamid=wamid or None, kind=out_kind(message), body=out_preview(message)[:4000],
                reply_to_wamid=reply_to, status="failed" if error else "sent", error=error,
                failed_at=utcnow() if error else None,
            )
        )
        if user_id and not error:
            await session.execute(update(User).where(User.id == user_id).values(last_outbound_at=utcnow()))
        await session.commit()


async def delete_user_data(session: AsyncSession, user_id: int) -> None:
    """Right to erasure: remove the user and everything personal; keep anonymous vote totals."""
    user = await session.get(User, user_id)
    if user is None:
        return
    await session.execute(update(PollVote).where(PollVote.user_id == user_id).values(user_id=None, age_group=None))
    await session.execute(delete(QALog).where(QALog.user_id == user_id))
    keys = [k for k in (user.wa_id, user.bsuid) if k]
    if keys:
        await session.execute(delete(SimEvent).where(SimEvent.sim_user.in_(keys)))
    await session.execute(delete(InboundMessage).where(InboundMessage.user_id == user_id))
    await session.execute(delete(OutboundMessage).where(OutboundMessage.user_id == user_id))
    await session.delete(user)


class Worker:
    def __init__(self, *, settings: Settings, sessions: async_sessionmaker[AsyncSession], queue: JobQueue, locks: UserLocks,
                 transport: Transport, engine: Engine, humanizer: Humanizer) -> None:
        self.settings = settings
        self.sessions = sessions
        self.queue = queue
        self.locks = locks
        self.transport = transport
        self.engine = engine
        self.humanizer = humanizer
        self._tasks: list[asyncio.Task] = []

    # ---------------------------------------------------------- lifecycle

    async def start(self) -> None:
        await self.recover()
        n = max(1, self.settings.worker_concurrency)
        self._tasks = [asyncio.create_task(self._consume(i), name=f"sauti-consumer-{i}") for i in range(n)]
        from .scheduler import scheduler_loop

        self._tasks.append(asyncio.create_task(scheduler_loop(self), name="sauti-scheduler"))
        log.info("worker started with %s consumers", n)

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks = []

    async def recover(self) -> None:
        """Requeue conversations left pending or stuck by a restart/crash."""
        cutoff = utcnow() - STUCK_AFTER
        async with self.sessions() as session:
            await session.execute(
                update(InboundMessage)
                .where(InboundMessage.status == "processing", InboundMessage.processing_started_at < cutoff)
                .values(status="pending")
            )
            users = (await session.execute(select(InboundMessage.user_id).where(InboundMessage.status == "pending").distinct())).scalars().all()
            await session.commit()
        for user_id in users:
            await self.queue.put({"type": "user", "user_id": user_id})

    async def _consume(self, index: int) -> None:
        while True:
            job = await self.queue.get(timeout=2.0)
            if job is None:
                continue
            try:
                if job.data.get("type") == "user":
                    await self.process_user(int(job.data["user_id"]))
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                log.exception("job failed: %s", job.data)
            finally:
                await self.queue.ack(job)

    # -------------------------------------------------------- per-user flow

    async def process_user(self, user_id: int) -> None:
        async with held(self.locks, user_id) as acquired:
            if not acquired:
                return  # another worker is talking to this user and will pick up new messages
            for _ in range(20):
                if not await self._handle_batch(user_id):
                    break
        if await self._has_pending(user_id):
            await self.queue.put({"type": "user", "user_id": user_id})

    async def _has_pending(self, user_id: int) -> bool:
        async with self.sessions() as session:
            return (
                await session.execute(
                    select(InboundMessage.id).where(InboundMessage.user_id == user_id, InboundMessage.status == "pending").limit(1)
                )
            ).first() is not None

    async def _claim(self, session: AsyncSession, user_id: int) -> list[InboundMessage]:
        cutoff = utcnow() - STUCK_AFTER
        rows = (
            await session.execute(
                select(InboundMessage)
                .where(
                    InboundMessage.user_id == user_id,
                    or_(InboundMessage.status == "pending",
                        (InboundMessage.status == "processing") & (InboundMessage.processing_started_at < cutoff)),
                )
                .order_by(InboundMessage.wa_timestamp, InboundMessage.id)
            )
        ).scalars().all()
        now = utcnow()
        for row in rows:
            row.status, row.processing_started_at = "processing", now
        return list(rows)

    async def _handle_batch(self, user_id: int) -> bool:
        async with self.sessions() as session:
            rows = await self._claim(session, user_id)
            if not rows:
                return False
            user = await session.get(User, user_id)
            if user is None:
                return False
            recipient = recipient_for(user)
            await session.commit()
        ids = [r.id for r in rows]
        first_received = min(r.received_at for r in rows)

        # 1) read the message like a person would; late arrivals join this batch
        await self.humanizer.sleep(
            self.humanizer.reading_delay([r.text for r in rows], interactive=all(r.reply_id for r in rows))
        )
        async with self.sessions() as session:
            late = await self._claim(session, user_id)
            await session.commit()
        ids += [r.id for r in late if r.id not in ids]

        async with self.sessions() as session:
            batch = list(
                (await session.execute(select(InboundMessage).where(InboundMessage.id.in_(ids)).order_by(InboundMessage.wa_timestamp, InboundMessage.id)))
                .scalars()
                .all()
            )
            last_wamid = batch[-1].wamid
            expects = self.engine.expects_reply(batch)

            # 2) blue ticks + "typing…"
            await self.transport.mark_read(recipient, last_wamid, typing=expects)
            typing_started = self.humanizer.clock()

            # 3) write the reply while "typing…" shows
            keepalive = asyncio.create_task(self._keep_typing(recipient, last_wamid)) if expects else None
            failed, error_text = False, ""
            try:
                user = await session.get(User, user_id)
                plan = await self.engine.handle(session, user, batch) if expects else Plan()
                await session.commit()
            except Exception as exc:  # noqa: BLE001
                log.exception("engine failed for user %s", user_id)
                await session.rollback()
                plan = Plan([OutText(C.pick("ai_error"))])
                failed, error_text = True, f"{type(exc).__name__}: {exc}"
            finally:
                if keepalive:
                    keepalive.cancel()

        # 4) deliver with human timing
        sent_any = await self._deliver(user_id, recipient, plan.messages, last_wamid, typing_started)
        if sent_any:
            await self._record_latency(first_received)

        # 5) bookkeeping
        async with self.sessions() as session:
            if "delete_user" in plan.after:
                await delete_user_data(session, user_id)
                await session.commit()
                return False
            values = {"status": "failed" if failed else "done", "processed_at": utcnow()}
            if failed:
                values["error"] = error_text[:2000]
            # Only rows this worker claimed for this user (never someone else's).
            await session.execute(
                update(InboundMessage)
                .where(InboundMessage.id.in_(ids), InboundMessage.user_id == user_id, InboundMessage.status == "processing")
                .values(**values)
            )
            await session.commit()
        return True

    async def _keep_typing(self, recipient: Recipient, wamid: str) -> None:
        try:
            while True:
                await asyncio.sleep(TYPING_REFRESH_EVERY)
                await self.transport.mark_read(recipient, wamid, typing=True)
        except asyncio.CancelledError:
            pass

    async def _deliver(self, user_id: int, recipient: Recipient, messages: list[OutMessage], last_wamid: str,
                       typing_started: float) -> bool:
        sent_any = False
        for i, message in enumerate(messages):
            if i > 0:
                await self.humanizer.sleep(self.humanizer.between_messages())
                await self.transport.mark_read(recipient, last_wamid, typing=True)
                typing_started = self.humanizer.clock()
            await self.humanizer.wait_until(typing_started, self.humanizer.typing_time(message))
            reply_to = last_wamid if getattr(message, "quote", False) else None
            try:
                wamid = await self.transport.send(recipient, message, reply_to=reply_to)
            except TransportError as exc:
                log.warning("send to user %s failed: %s", user_id, exc)
                await record_outbound(self.sessions, user_id, message, wamid=None, reply_to=reply_to,
                                      error={"code": exc.code, "message": str(exc)})
                if not exc.retryable:
                    break
                continue
            sent_any = True
            await record_outbound(self.sessions, user_id, message, wamid=wamid, reply_to=reply_to)
        return sent_any

    async def _record_latency(self, first_received) -> None:  # noqa: ANN001
        seconds = (utcnow() - first_received).total_seconds()
        async with self.sessions() as session:
            session.add(Metric(name="reply_seconds", value=seconds))
            await session.commit()
