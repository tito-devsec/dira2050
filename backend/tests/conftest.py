from __future__ import annotations

import random
import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.ai.local_provider import LocalProvider
from app.bot.engine import Engine
from app.bot.humanize import Humanizer
from app.config import Settings
from app.db import Base, dispose_engine, init_engine, session_factory
from app.db.models import User
from app.knowledge.index import KnowledgeIndex
from app.knowledge.seed import seed_all
from app.services.inbox import ingest
from app.whatsapp.types import OutButtons, OutList, OutText
from app.whatsapp.webhook import build_inbound_payload, parse_webhook
from app.worker.queue import MemoryLocks, MemoryQueue
from app.worker.runner import Worker


def make_settings(tmp_path, **overrides) -> Settings:  # noqa: ANN001, ANN003
    values = dict(
        _env_file=None,
        app_env="test",
        database_url=f"sqlite+aiosqlite:///{tmp_path.as_posix()}/test.db",
        data_dir=tmp_path,
        humanize=False,
        humanize_speed=0,
        whatsapp_mode="simulator",
        ai_provider="local",
        seed_on_startup=True,
        seed_demo_poll=True,
        meta_app_secret="test-app-secret",
        meta_verify_token="verify-me",
        secret_key="s" * 48,
        rate_limit_per_minute=1000,
        admin_username="staff",
        admin_password="correct horse battery",
    )
    values.update(overrides)
    settings = Settings(**values)
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    return settings


@pytest.fixture
def settings(tmp_path):  # noqa: ANN001, ANN201
    return make_settings(tmp_path)


@pytest.fixture
async def db(settings):  # noqa: ANN001, ANN201
    engine = init_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield session_factory()
    await dispose_engine()


class RecordingTransport:
    """Captures read receipts, typing and sends in order."""

    name = "recording"

    def __init__(self) -> None:
        self.events: list[tuple] = []
        self.count = 0

    async def mark_read(self, recipient, wamid, *, typing=False):  # noqa: ANN001, ANN201
        self.events.append(("read", wamid, typing))
        return True

    async def send(self, recipient, message, *, reply_to=None):  # noqa: ANN001, ANN201
        self.count += 1
        self.events.append(("send", message, reply_to, recipient))
        return f"wamid.OUT.{self.count}"

    async def aclose(self) -> None:
        return None

    def sent(self) -> list:
        return [e[1] for e in self.events if e[0] == "send"]


@pytest.fixture
async def bot(settings, db):  # noqa: ANN001, ANN201
    async with db() as s:
        await seed_all(s, demo_poll=True)
        await s.commit()
    knowledge = KnowledgeIndex()
    await knowledge.refresh(db, force=True)
    engine = Engine(settings, LocalProvider(rng=random.Random(3)), knowledge, rng=random.Random(7))
    transport = RecordingTransport()
    queue, locks = MemoryQueue(), MemoryLocks()
    worker = Worker(settings=settings, sessions=db, queue=queue, locks=locks, transport=transport, engine=engine,
                    humanizer=Humanizer(enabled=False))
    return SimpleNamespace(settings=settings, db=db, engine=engine, transport=transport, queue=queue, worker=worker,
                           knowledge=knowledge)


async def chat(bot, text: str | None = None, *, reply_id: str | None = None, title: str | None = None,  # noqa: ANN001
               kind: str = "button_reply", wa_id: str | None = "255711000001", bsuid: str | None = None,
               name: str = "Asha Mohamed") -> list:
    """Send one message through webhook ingestion + the worker; return the bot's new messages."""
    before = len(bot.transport.events)
    payload = build_inbound_payload(wamid=f"wamid.IN.{uuid.uuid4().hex}", wa_id=wa_id, bsuid=bsuid, name=name, text=text,
                                    reply_id=reply_id, reply_title=title, reply_kind=kind)
    await ingest(parse_webhook(payload), bot.db, bot.queue)
    async with bot.db() as s:
        stmt = select(User).where(User.bsuid == bsuid) if bsuid else select(User).where(User.wa_id == wa_id)
        user = (await s.execute(stmt)).scalar_one()
    await bot.worker.process_user(user.id)
    return [e[1] for e in bot.transport.events[before:] if e[0] == "send"]


async def onboard(bot, **who) -> None:  # noqa: ANN001, ANN003
    await chat(bot, "Habari", **who)
    await chat(bot, reply_id="consent:yes", title="✅ Nakubali", **who)
    await chat(bot, reply_id="region:dar", title="Dar es Salaam", kind="list_reply", **who)
    await chat(bot, reply_id="age:20-24", title="20–24", kind="list_reply", **who)


def text_of(messages: list) -> str:
    out = []
    for m in messages:
        if isinstance(m, OutText | OutButtons | OutList):
            out.append(m.body)
        elif hasattr(m, "caption"):
            out.append(m.caption or "")
    return "\n---\n".join(out)
