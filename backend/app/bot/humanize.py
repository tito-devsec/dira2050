"""Timing that makes the bot feel like a person on the other end.

- a short *reading* pause before the blue ticks appear,
- "typing…" while the answer is written, sized to the message length,
- a small breath between the two parts of a split reply.

`speed` scales everything (0 disables delays, e.g. in tests). Typing time
already spent generating an AI answer is subtracted, so slow answers are not
delayed further.
"""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable, Sequence

from ..whatsapp.types import (
    OutButtons,
    OutImage,
    OutList,
    OutMessage,
    OutTemplate,
    OutText,
)

TYPING_INDICATOR_LIFETIME = 25.0  # WhatsApp hides "typing…" after 25 s
TYPING_REFRESH_EVERY = 20.0


class Humanizer:
    def __init__(self, *, enabled: bool = True, speed: float = 1.0, chars_per_second: float = 26.0,
                 rng: random.Random | None = None, sleep: Callable[[float], Awaitable[None]] | None = None,
                 clock: Callable[[], float] | None = None) -> None:
        self.enabled = enabled and speed > 0
        self.speed = speed
        self.cps = max(chars_per_second, 5.0)
        self.rng = rng or random.Random()
        self._sleep = sleep or asyncio.sleep
        self.clock = clock or time.monotonic

    def _scale(self, seconds: float) -> float:
        return max(0.0, seconds * self.speed) if self.enabled else 0.0

    # ------------------------------------------------------------- timings

    def reading_delay(self, texts: Sequence[str | None], *, interactive: bool = False) -> float:
        """Time to "read" the user's message(s) before the blue ticks."""
        if interactive:
            return self._scale(self.rng.uniform(0.35, 0.9))
        chars = sum(len(t or "") for t in texts)
        base = 0.6 + min(chars, 400) * 0.006
        return self._scale(min(max(base * self.rng.uniform(0.85, 1.2), 0.7), 2.8))

    def typing_time(self, message: OutMessage) -> float:
        """How long "typing…" shows before `message` lands."""
        if isinstance(message, OutText):
            # People type the first lines at full speed and then speed up (thinking is done);
            # growth slows after ~120 chars so long answers never keep anyone waiting.
            n = len(message.body)
            cps = self.cps * self.rng.uniform(0.85, 1.15)
            seconds = 0.6 + min(n, 120) / cps + max(n - 120, 0) / (cps * 2.5)
            seconds = min(max(seconds, 1.0), 6.5)
        elif isinstance(message, (OutButtons, OutList)):
            seconds = min(max(0.8 + len(message.body) / (self.cps * 1.8), 1.0), 4.0)
        elif isinstance(message, OutImage):
            seconds = self.rng.uniform(1.6, 2.8)
        elif isinstance(message, OutTemplate):
            seconds = 0.0
        else:  # pragma: no cover
            seconds = 1.0
        return self._scale(seconds)

    def between_messages(self) -> float:
        """The breath between part 1 and part 2 of a split reply."""
        return self._scale(self.rng.uniform(0.5, 1.2))

    # ------------------------------------------------------------- waiting

    async def sleep(self, seconds: float) -> None:
        if seconds > 0:
            await self._sleep(seconds)

    async def wait_until(self, started: float, target: float) -> None:
        """Sleep so that at least `target` seconds have passed since `started`."""
        await self.sleep(target - (self.clock() - started))
