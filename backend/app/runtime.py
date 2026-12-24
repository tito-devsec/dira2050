"""Builds and tears down everything the API and worker share."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from .ai import build_provider
from .ai.base import AIProvider
from .bot.engine import Engine
from .bot.humanize import Humanizer
from .config import Settings
from .db import get_engine, session_factory
from .knowledge.index import KnowledgeIndex
from .whatsapp import TransportRouter, build_transport
from .worker.queue import JobQueue, UserLocks, build_queue
from .worker.runner import Worker

log = logging.getLogger("sauti.runtime")


@dataclass
class Runtime:
    settings: Settings
    sessions: async_sessionmaker[AsyncSession]
    transport: TransportRouter
    ai: AIProvider
    knowledge: KnowledgeIndex
    engine: Engine
    humanizer: Humanizer
    queue: JobQueue
    locks: UserLocks
    worker: Worker | None = None


async def migrate(engine: AsyncEngine) -> None:
    """Apply Alembic migrations (creates the schema on a fresh database)."""
    from alembic import command
    from alembic.config import Config

    from .config import BASE_DIR

    cfg = Config(str(BASE_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BASE_DIR / "migrations"))

    def run(sync_conn) -> None:  # noqa: ANN001
        cfg.attributes["connection"] = sync_conn
        command.upgrade(cfg, "head")

    async with engine.begin() as conn:
        await conn.run_sync(run)


async def build_runtime(settings: Settings, *, start_worker: bool) -> Runtime:
    sessions = session_factory()
    transport = build_transport(settings)
    ai = build_provider(settings)
    knowledge = KnowledgeIndex()
    await knowledge.refresh(sessions, force=True)
    engine = Engine(settings, ai, knowledge)
    humanizer = Humanizer(enabled=settings.humanize, speed=settings.humanize_speed,
                          chars_per_second=settings.typing_chars_per_second)
    queue, locks = build_queue(settings.redis_url)
    rt = Runtime(settings=settings, sessions=sessions, transport=transport, ai=ai, knowledge=knowledge, engine=engine,
                 humanizer=humanizer, queue=queue, locks=locks)
    if start_worker:
        rt.worker = Worker(settings=settings, sessions=sessions, queue=queue, locks=locks, transport=transport, engine=engine,
                           humanizer=humanizer)
        await rt.worker.start()
    log.info("runtime ready (whatsapp=%s, ai=%s, queue=%s, worker=%s)", settings.whatsapp_mode, ai.name,
             "redis" if settings.redis_url else "memory", "on" if start_worker else "off")
    return rt


async def close_runtime(rt: Runtime) -> None:
    if rt.worker:
        await rt.worker.stop()
    await rt.transport.aclose()
    await rt.ai.aclose()
    await rt.queue.close()
    await rt.locks.close()


def should_run_worker_in_api(settings: Settings) -> bool:
    # Without Redis the queue lives in this process, so the worker must too.
    return settings.redis_url is None or settings.run_worker_in_api


__all__ = ["Runtime", "build_runtime", "close_runtime", "get_engine", "migrate", "should_run_worker_in_api"]
