"""Background schedule: weekly reminders and data-retention clean-up."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import TYPE_CHECKING

from sqlalchemy import delete, update

from ..db import utcnow
from ..db.models import InboundMessage, Metric, OutboundMessage, SimEvent
from ..services.reminders import is_due, send_weekly

if TYPE_CHECKING:
    from .runner import Worker

log = logging.getLogger("sauti.scheduler")


async def cleanup(worker: Worker) -> None:
    s = worker.settings
    now = utcnow()
    async with worker.sessions() as session:
        await session.execute(
            update(InboundMessage).where(InboundMessage.received_at < now - timedelta(days=s.raw_payload_retention_days),
                                         InboundMessage.raw.is_not(None)).values(raw=None)
        )
        old = now - timedelta(days=s.message_text_retention_days)
        await session.execute(update(InboundMessage).where(InboundMessage.received_at < old).values(text=None))
        await session.execute(delete(OutboundMessage).where(OutboundMessage.created_at < old))
        await session.execute(delete(SimEvent).where(SimEvent.created_at < now - timedelta(days=7)))
        await session.execute(delete(Metric).where(Metric.created_at < now - timedelta(days=90)))
        await session.commit()


async def scheduler_loop(worker: Worker, *, every: float = 60.0) -> None:
    last_cleanup = None
    while True:
        try:
            now = utcnow()
            if is_due(worker.settings, now):
                await send_weekly(worker.settings, worker.sessions, worker.transport)
            if last_cleanup is None or now - last_cleanup > timedelta(hours=24):
                await cleanup(worker)
                last_cleanup = now
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("scheduler tick failed")
        await asyncio.sleep(every)
