"""Webhook ingestion: store messages once, resolve the user, queue the work.

Runs inside the webhook request, so it only does quick database writes;
everything slow (AI, typing delays) happens in the worker.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..bot.engine import SILENT_TYPES
from ..db import utcnow
from ..db.models import InboundMessage, OutboundMessage, User
from ..whatsapp.types import IncomingMessage, StatusUpdate, WebhookBatch

log = logging.getLogger("sauti.inbox")

STATUS_RANK = {"sent": 1, "delivered": 2, "read": 3}
SIMULATOR_PHONE_ID = "SIMULATOR"


@dataclass(slots=True)
class IngestResult:
    stored: int = 0
    duplicates: int = 0
    statuses: int = 0
    users: set[int] = field(default_factory=set)


async def find_user(session: AsyncSession, *, wa_id: str | None, bsuid: str | None) -> User | None:
    if bsuid:
        user = (await session.execute(select(User).where(User.bsuid == bsuid))).scalar_one_or_none()
        if user:
            return user
    if wa_id:
        return (await session.execute(select(User).where(User.wa_id == wa_id))).scalar_one_or_none()
    return None


async def resolve_user(session: AsyncSession, m: IncomingMessage) -> User:
    user = await find_user(session, wa_id=m.wa_id, bsuid=m.bsuid)
    is_test = m.phone_number_id == SIMULATOR_PHONE_ID
    if user is None:
        user = User(bsuid=m.bsuid, wa_id=m.wa_id, parent_bsuid=m.parent_bsuid, display_name=m.profile_name,
                    username=m.username, is_test=is_test)
        session.add(user)
        await session.flush()
        return user
    if m.bsuid and user.bsuid != m.bsuid:
        user.bsuid = m.bsuid
    if m.wa_id and user.wa_id != m.wa_id:
        other = (await session.execute(select(User).where(User.wa_id == m.wa_id, User.id != user.id))).scalar_one_or_none()
        if other and other.bsuid:  # the number moved to this user; free it first
            other.wa_id = None
            await session.flush()
        if other is None or other.wa_id is None:
            user.wa_id = m.wa_id
    if m.parent_bsuid:
        user.parent_bsuid = m.parent_bsuid
    if m.profile_name:
        user.display_name = m.profile_name[:120]
    if m.username:
        user.username = m.username[:64]
    return user


async def _apply_system(session: AsyncSession, user: User, system: dict) -> None:
    """Identity changes announced by WhatsApp (number or BSUID changed)."""
    kind = system.get("type")
    new_wa = system.get("new_wa_id") or system.get("wa_id")
    new_bsuid = system.get("new_user_id") or system.get("user_id")
    if kind == "user_changed_number" and new_wa:
        user.wa_id = new_wa
    if kind in ("user_changed_user_id", "user_changed_number") and new_bsuid:
        user.bsuid = new_bsuid
    log.info("user %s identity change: %s", user.id, kind)


async def _apply_status(session: AsyncSession, st: StatusUpdate) -> bool:
    msg = (await session.execute(select(OutboundMessage).where(OutboundMessage.wamid == st.wamid))).scalar_one_or_none()
    if msg is None:
        return False
    when = st.timestamp or utcnow()
    if st.status == "failed":
        msg.status, msg.failed_at = "failed", when
        msg.error = {"errors": st.errors}
        log.warning("message %s failed: %s", st.wamid, st.errors)
    elif STATUS_RANK.get(st.status, 0) > STATUS_RANK.get(msg.status, 0) and msg.status != "failed":
        msg.status = st.status
        if st.status == "delivered":
            msg.delivered_at = when
        elif st.status == "read":
            msg.read_at = when
            msg.delivered_at = msg.delivered_at or when
    return True


async def _store(session: AsyncSession, batch: WebhookBatch, result: IngestResult) -> None:
    for m in batch.messages:
        if not (m.wa_id or m.bsuid):
            log.warning("message %s has no sender identity; skipped", m.wamid)
            continue
        exists = (await session.execute(select(InboundMessage.id).where(InboundMessage.wamid == m.wamid))).scalar_one_or_none()
        if exists:
            result.duplicates += 1
            continue
        user = await resolve_user(session, m)
        if m.type == "system" and m.system:
            await _apply_system(session, user, m.system)
        silent = m.type in SILENT_TYPES
        session.add(
            InboundMessage(
                wamid=m.wamid, user_id=user.id, msg_type=m.type, text=m.text, reply_id=m.reply_id, context_wamid=m.context_wamid,
                raw=m.raw, wa_timestamp=m.timestamp, status="ignored" if silent else "pending",
                processed_at=utcnow() if silent else None,
            )
        )
        if not silent:
            user.last_inbound_at = utcnow()
            result.users.add(user.id)
        result.stored += 1
    for st in batch.statuses:
        if await _apply_status(session, st):
            result.statuses += 1


async def ingest(batch: WebhookBatch, sessions: async_sessionmaker[AsyncSession], queue) -> IngestResult:  # noqa: ANN001
    result = IngestResult()
    for attempt in range(3):
        result = IngestResult()
        async with sessions() as session:
            try:
                await _store(session, batch, result)
                await session.commit()
                break
            except IntegrityError:
                # Two deliveries raced (same user or same message); the retry sees the winner's rows.
                await session.rollback()
                if attempt == 2:
                    raise
    for user_id in result.users:
        await queue.put({"type": "user", "user_id": user_id})
    return result
