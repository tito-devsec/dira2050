"""Job queue + per-user locks.

- Redis (production): a stream with a consumer group gives at-least-once
  delivery across many worker processes; crashed jobs are reclaimed.
- Memory (development/tests): an asyncio queue inside the API process.

Per-user locks guarantee one conversation is never answered by two workers
at once, so replies always arrive in order.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import secrets
import socket
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

log = logging.getLogger("sauti.queue")


@dataclass(slots=True)
class Job:
    data: dict[str, Any]
    receipt: str | None = None  # Redis stream entry id


class JobQueue(Protocol):
    async def put(self, data: dict[str, Any]) -> None: ...
    async def get(self, timeout: float = 5.0) -> Job | None: ...
    async def ack(self, job: Job) -> None: ...
    async def close(self) -> None: ...


class UserLocks(Protocol):
    async def acquire(self, user_id: int) -> str | None: ...
    async def release(self, user_id: int, token: str) -> None: ...
    async def extend(self, user_id: int, token: str) -> None: ...
    async def close(self) -> None: ...


# ------------------------------------------------------------------ memory


class MemoryQueue:
    def __init__(self) -> None:
        self._q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def put(self, data: dict[str, Any]) -> None:
        await self._q.put(data)

    async def get(self, timeout: float = 5.0) -> Job | None:
        try:
            return Job(await asyncio.wait_for(self._q.get(), timeout))
        except TimeoutError:
            return None

    async def ack(self, job: Job) -> None:
        self._q.task_done()

    async def join(self) -> None:
        await self._q.join()

    async def close(self) -> None:
        return None


class MemoryLocks:
    def __init__(self) -> None:
        self._held: dict[int, str] = {}

    async def acquire(self, user_id: int) -> str | None:
        if user_id in self._held:
            return None
        token = secrets.token_hex(8)
        self._held[user_id] = token
        return token

    async def release(self, user_id: int, token: str) -> None:
        if self._held.get(user_id) == token:
            del self._held[user_id]

    async def extend(self, user_id: int, token: str) -> None:
        return None

    async def close(self) -> None:
        return None


# ------------------------------------------------------------------- redis

_RELEASE = "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end"
_EXTEND = "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('pexpire', KEYS[1], ARGV[2]) else return 0 end"


class RedisQueue:
    def __init__(self, url: str, *, stream: str = "sauti:jobs", group: str = "workers", reclaim_idle_ms: int = 120_000) -> None:
        import redis.asyncio as redis

        self.r = redis.from_url(url, decode_responses=True)
        self.stream, self.group = stream, group
        self.consumer = f"{socket.gethostname()}-{os.getpid()}-{secrets.token_hex(3)}"
        self.reclaim_idle_ms = reclaim_idle_ms
        self._ready = False

    async def _ensure(self) -> None:
        if self._ready:
            return
        try:
            await self.r.xgroup_create(self.stream, self.group, id="0", mkstream=True)
        except Exception as exc:  # noqa: BLE001 - BUSYGROUP: already exists
            if "BUSYGROUP" not in str(exc):
                raise
        self._ready = True

    async def put(self, data: dict[str, Any]) -> None:
        await self._ensure()
        await self.r.xadd(self.stream, {"job": json.dumps(data)}, maxlen=100_000, approximate=True)

    async def get(self, timeout: float = 5.0) -> Job | None:
        await self._ensure()
        # First take over jobs whose worker died mid-way.
        claimed = await self.r.xautoclaim(self.stream, self.group, self.consumer, min_idle_time=self.reclaim_idle_ms,
                                          start_id="0-0", count=1)
        entries = claimed[1] if claimed and len(claimed) > 1 else []
        if not entries:
            resp = await self.r.xreadgroup(self.group, self.consumer, {self.stream: ">"}, count=1, block=int(timeout * 1000))
            entries = resp[0][1] if resp else []
        for entry_id, fields in entries:
            if fields and "job" in fields:
                return Job(json.loads(fields["job"]), receipt=entry_id)
            await self.r.xack(self.stream, self.group, entry_id)
        return None

    async def ack(self, job: Job) -> None:
        if job.receipt:
            await self.r.xack(self.stream, self.group, job.receipt)
            await self.r.xdel(self.stream, job.receipt)

    async def close(self) -> None:
        await self.r.aclose()


class RedisLocks:
    def __init__(self, url: str, *, ttl_ms: int = 90_000) -> None:
        import redis.asyncio as redis

        self.r = redis.from_url(url, decode_responses=True)
        self.ttl_ms = ttl_ms

    @staticmethod
    def _key(user_id: int) -> str:
        return f"sauti:lock:user:{user_id}"

    async def acquire(self, user_id: int) -> str | None:
        token = secrets.token_hex(8)
        ok = await self.r.set(self._key(user_id), token, nx=True, px=self.ttl_ms)
        return token if ok else None

    async def release(self, user_id: int, token: str) -> None:
        await self.r.eval(_RELEASE, 1, self._key(user_id), token)

    async def extend(self, user_id: int, token: str) -> None:
        await self.r.eval(_EXTEND, 1, self._key(user_id), token, self.ttl_ms)

    async def close(self) -> None:
        await self.r.aclose()


@asynccontextmanager
async def held(locks: UserLocks, user_id: int, *, renew_every: float = 30.0):
    """Hold a user lock (renewed in the background); yields False if busy."""
    token = await locks.acquire(user_id)
    if token is None:
        yield False
        return

    async def renew() -> None:
        while True:
            await asyncio.sleep(renew_every)
            try:
                await locks.extend(user_id, token)
            except Exception as exc:  # noqa: BLE001
                log.warning("lock renew failed for user %s: %s", user_id, exc)

    task = asyncio.create_task(renew())
    try:
        yield True
    finally:
        task.cancel()
        await locks.release(user_id, token)


def build_queue(redis_url: str | None) -> tuple[JobQueue, UserLocks]:
    if redis_url:
        return RedisQueue(redis_url), RedisLocks(redis_url)
    return MemoryQueue(), MemoryLocks()
