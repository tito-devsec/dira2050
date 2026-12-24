"""Per-batch conversation context shared by the engine and the flows."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from ..ai.base import AIProvider
from ..config import Settings
from ..db.models import User
from ..knowledge.index import KnowledgeIndex
from ..whatsapp.types import Button, OutButtons, OutMessage
from . import copy as C


@dataclass
class Ctx:
    settings: Settings
    session: AsyncSession
    user: User
    ai: AIProvider
    knowledge: KnowledgeIndex
    rng: random.Random
    now: datetime
    data: dict = field(default_factory=dict)  # working copy of user.state_data
    out: list[OutMessage] = field(default_factory=list)
    after: list[str] = field(default_factory=list)  # actions for after delivery, e.g. "delete_user"

    # ------------------------------------------------------------ helpers

    def say(self, message: OutMessage) -> None:
        self.out.append(message)

    def pick(self, key: str, **fmt: str) -> str:
        return C.pick(key, self.data, self.rng, **fmt)

    @property
    def name(self) -> str | None:
        return self.user.first_name()

    def name_comma(self) -> str:
        return C.name_comma(self.name)

    def set_state(self, state: str) -> None:
        self.user.state = state

    def menu(self, intro: str | None = None) -> None:
        """Main menu: three services as reply buttons."""
        body = f"{intro}\n\n{self.pick('menu')}" if intro else self.pick("menu")
        self.say(
            OutButtons(
                body=body,
                buttons=[
                    Button("menu:ai", C.BUTTONS["ai"]),
                    Button("menu:tracker", C.BUTTONS["tracker"]),
                    Button("menu:poll", C.BUTTONS["poll"]),
                ],
                footer="Andika menyu wakati wowote",
            )
        )
        self.set_state("menu")
