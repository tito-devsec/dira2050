"""The AI module contract. Any provider (OpenAI, your own HTTP service, local) fits it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


class AIError(Exception):
    """The AI module failed or is unreachable; the bot apologises and logs it."""


@dataclass(slots=True)
class SourcePassage:
    number: int  # 1-based, as shown to the model ("[1]")
    chunk_id: int
    short_title: str  # e.g. "Dira 2050"
    page_label: str | None  # e.g. "9"
    text: str
    keyword: float = 0.0  # 0..1
    vector: float = 0.0  # cosine similarity
    language: str = "sw"  # language of the passage text
    source_url: str | None = None

    @property
    def citation(self) -> str:
        page = "p." if self.language == "en" else "uk."
        return f"{self.short_title}, {page} {self.page_label}" if self.page_label else self.short_title


@dataclass(slots=True)
class Turn:
    question: str
    answer: str


@dataclass(slots=True)
class AnswerRequest:
    question: str
    passages: list[SourcePassage]
    history: list[Turn] = field(default_factory=list)
    user_name: str | None = None
    region: str | None = None
    age_group: str | None = None
    language: str = "sw"  # the language to answer in ("sw" or "en")


@dataclass(slots=True)
class AnswerDraft:
    on_topic: bool
    answer: str
    used_passages: list[int] = field(default_factory=list)  # passage numbers
    follow_up: str = ""
    model: str | None = None


@dataclass(slots=True)
class Moderation:
    flagged: bool = False
    categories: list[str] = field(default_factory=list)

    @property
    def self_harm(self) -> bool:
        return any(c.startswith("self-harm") for c in self.categories)


class AIProvider(Protocol):
    name: str
    supports_embeddings: bool
    embedding_model: str | None

    async def embed(self, texts: list[str]) -> list[list[float]]: ...

    async def moderate(self, text: str) -> Moderation: ...

    async def answer(self, request: AnswerRequest) -> AnswerDraft: ...

    async def aclose(self) -> None: ...
