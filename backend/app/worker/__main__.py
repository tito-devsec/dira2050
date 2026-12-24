"""Standalone worker process:  python -m app.worker  (use with REDIS_URL set)."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import signal

from ..config import get_settings
from ..db import dispose_engine, get_engine, init_engine
from ..logging_setup import setup_logging
from ..runtime import build_runtime, close_runtime, migrate

log = logging.getLogger("sauti.worker.main")


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level, json_logs=settings.json_logs)
    problems = settings.problems()
    if problems:
        raise SystemExit("Configuration problems:\n- " + "\n- ".join(problems))
    if not settings.redis_url:
        log.warning("REDIS_URL is not set: a separate worker cannot see the API's in-memory queue. "
                    "Run the API alone (it starts its own worker) or configure Redis.")
    init_engine(settings.database_url, echo=settings.db_echo, pool_size=settings.db_pool_size)
    if settings.auto_migrate:
        await migrate(get_engine())
    rt = await build_runtime(settings, start_worker=True)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError, AttributeError):  # Windows has no add_signal_handler
            loop.add_signal_handler(sig, stop.set)
    try:
        await stop.wait()
    finally:
        await close_runtime(rt)
        await dispose_engine()


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main())
