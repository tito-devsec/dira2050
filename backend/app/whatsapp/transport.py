"""The interface every WhatsApp transport implements, plus the router."""

from __future__ import annotations

from typing import Protocol

from .types import OutMessage, Recipient


class TransportError(Exception):
    """A send failed. `retryable` tells the worker whether trying later can help."""

    def __init__(self, message: str, *, code: int | None = None, status: int | None = None, retryable: bool = False,
                 details: dict | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.retryable = retryable
        self.details = details or {}


class Transport(Protocol):
    name: str

    async def mark_read(self, recipient: Recipient, wamid: str, *, typing: bool = False) -> bool:
        """Blue ticks on `wamid` (and every earlier message); optionally show "typing…"."""

    async def send(self, recipient: Recipient, message: OutMessage, *, reply_to: str | None = None) -> str:
        """Send one message and return its WhatsApp message id (wamid)."""

    async def aclose(self) -> None: ...


class TransportRouter:
    """Sends simulator test users through the simulator, everyone else through Meta."""

    name = "router"

    def __init__(self, primary: Transport, simulator: Transport | None) -> None:
        self.primary = primary
        self.simulator = simulator

    def pick(self, recipient: Recipient) -> Transport:
        if recipient.is_test and self.simulator is not None:
            return self.simulator
        return self.primary

    async def mark_read(self, recipient: Recipient, wamid: str, *, typing: bool = False) -> bool:
        return await self.pick(recipient).mark_read(recipient, wamid, typing=typing)

    async def send(self, recipient: Recipient, message: OutMessage, *, reply_to: str | None = None) -> str:
        return await self.pick(recipient).send(recipient, message, reply_to=reply_to)

    async def aclose(self) -> None:
        await self.primary.aclose()
        if self.simulator is not None and self.simulator is not self.primary:
            await self.simulator.aclose()
