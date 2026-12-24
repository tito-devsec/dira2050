"""In-memory hybrid search over approved passages (BM25 keywords + embeddings).

A few thousand passages (Dira 2050 + FYDP IV) fit comfortably in memory, so
search needs no extra database extension and works the same on SQLite and
PostgreSQL. The index reloads itself when documents are approved or changed.
"""

from __future__ import annotations

import asyncio
import logging
import math
import time
from collections import Counter
from dataclasses import dataclass, field

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..db.models import Chunk, CuratedAnswer, Document
from .text import tokens

log = logging.getLogger("sauti.knowledge")


@dataclass(slots=True)
class Passage:
    chunk_id: int
    document_id: int
    short_title: str
    page_label: str | None
    heading: str | None
    text: str
    embedding: np.ndarray | None = None
    language: str = "sw"
    source_url: str | None = None

    @property
    def citation(self) -> str:
        page = "p." if self.language == "en" else "uk."
        return f"{self.short_title}, {page} {self.page_label}" if self.page_label else self.short_title


@dataclass(slots=True)
class Hit:
    passage: Passage
    score: float  # fused score (higher is better)
    keyword: float = 0.0  # normalised BM25 (0..1)
    vector: float = 0.0  # cosine similarity (-1..1)


@dataclass(slots=True)
class CuratedEntry:
    id: int
    question: str
    answer: str
    source_note: str | None
    tokens: set[str]
    embedding: np.ndarray | None


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.4, b: float = 0.72) -> None:
        self.k1, self.b = k1, b
        self.tfs = [Counter(d) for d in docs]
        self.lens = [len(d) for d in docs]
        self.avgdl = (sum(self.lens) / len(self.lens)) if self.lens else 1.0
        df: Counter[str] = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = [0.0] * len(self.tfs)
        for term in set(query):
            idf = self.idf.get(term)
            if idf is None:
                continue
            weight = idf * (0.5 if term.startswith("~") else 1.0)
            for i, tf in enumerate(self.tfs):
                f = tf.get(term)
                if f:
                    denom = f + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avgdl)
                    out[i] += weight * f * (self.k1 + 1) / denom
        return out

    def max_possible(self, query: list[str]) -> float:
        return sum(self.idf.get(t, 0.0) * (0.5 if t.startswith("~") else 1.0) * (self.k1 + 1) for t in set(query)) or 1.0


def to_vector(blob: bytes | None) -> np.ndarray | None:
    if not blob:
        return None
    v = np.frombuffer(blob, dtype=np.float32)
    n = float(np.linalg.norm(v))
    return v / n if n else None


def to_blob(vector: list[float] | np.ndarray) -> bytes:
    return np.asarray(vector, dtype=np.float32).tobytes()


@dataclass
class KnowledgeIndex:
    passages: list[Passage] = field(default_factory=list)
    curated: list[CuratedEntry] = field(default_factory=list)
    signature: tuple = ()
    _bm25: BM25 | None = None
    # Per language: the passage rows and a BM25 over just those, so adding documents in one language never
    # changes the scores (or the answers) in the other.
    _by_lang: dict[str, tuple[list[int], BM25]] = field(default_factory=dict)
    _matrix: np.ndarray | None = None
    _matrix_rows: list[int] = field(default_factory=list)
    _checked_at: float = 0.0
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    # --------------------------------------------------------------- load

    async def _signature(self, session: AsyncSession) -> tuple:
        docs = (
            await session.execute(
                select(func.count(Document.id), func.max(Document.updated_at), func.sum(Document.chunk_count)).where(
                    Document.status == "approved"
                )
            )
        ).one()
        cur = (await session.execute(select(func.count(CuratedAnswer.id), func.max(CuratedAnswer.updated_at)))).one()
        embedded = (
            await session.execute(
                select(func.count(Chunk.id)).join(Document).where(Document.status == "approved", Chunk.embedding.is_not(None))
            )
        ).scalar_one()
        return (tuple(docs), tuple(cur), embedded)

    async def refresh(self, sessions: async_sessionmaker[AsyncSession], *, force: bool = False, max_age: float = 20.0) -> None:
        if not force and time.monotonic() - self._checked_at < max_age:
            return
        async with self._lock:
            if not force and time.monotonic() - self._checked_at < max_age:
                return
            async with sessions() as session:
                sig = await self._signature(session)
                if force or sig != self.signature:
                    await self._load(session)
                    self.signature = sig
            self._checked_at = time.monotonic()

    async def _load(self, session: AsyncSession) -> None:
        rows = (
            await session.execute(
                select(Chunk, Document.short_title, Document.language, Document.source_url)
                .join(Document)
                .where(Document.status == "approved")
                .order_by(Document.id, Chunk.ordinal)
            )
        ).all()
        passages = [
            Passage(
                chunk_id=c.id, document_id=c.document_id, short_title=short, page_label=c.page_label,
                heading=c.heading, text=c.text, embedding=to_vector(c.embedding), language=lang or "sw", source_url=url,
            )
            for c, short, lang, url in rows
        ]
        self.passages = passages
        docs = [tokens(f"{p.heading or ''} {p.text}", expand=False) for p in passages]
        self._bm25 = BM25(docs)
        self._by_lang = {}
        for lang in sorted({p.language for p in passages}):
            members = [i for i, p in enumerate(passages) if p.language == lang]
            self._by_lang[lang] = (members, BM25([docs[i] for i in members]))
        with_vec = [(i, p.embedding) for i, p in enumerate(passages) if p.embedding is not None]
        dims = {v.shape[0] for _, v in with_vec}
        if with_vec and len(dims) == 1:
            self._matrix = np.vstack([v for _, v in with_vec])
            self._matrix_rows = [i for i, _ in with_vec]
        else:
            self._matrix, self._matrix_rows = None, []

        cur_rows = (await session.execute(select(CuratedAnswer).where(CuratedAnswer.status == "approved"))).scalars().all()
        self.curated = [
            CuratedEntry(id=c.id, question=c.question, answer=c.answer, source_note=c.source_note,
                         tokens=set(tokens(c.question)), embedding=to_vector(c.embedding))
            for c in cur_rows
        ]
        log.info("knowledge index loaded: %s passages (%s embedded), %s curated answers",
                 len(passages), len(self._matrix_rows), len(self.curated))

    # ------------------------------------------------------------- search

    @property
    def has_vectors(self) -> bool:
        return self._matrix is not None

    @property
    def languages(self) -> set[str]:
        return set(self._by_lang)

    def search(self, query: str, query_vector: list[float] | None = None, *, k: int = 6, lang: str | None = None) -> list[Hit]:
        """Best passages for `query`. With `lang`, only passages in that language (when there are any)."""
        if not self.passages or self._bm25 is None:
            return []
        rows, bm25 = self._by_lang.get(lang, (None, None)) if lang else (None, None)
        if rows is None or bm25 is None:
            rows, bm25 = list(range(len(self.passages))), self._bm25
        q_tokens = tokens(query, expand=True)
        kw_raw = bm25.scores(q_tokens) if q_tokens else [0.0] * len(rows)
        ceiling = bm25.max_possible(q_tokens) if q_tokens else 1.0
        kw = [min(s / ceiling, 1.0) for s in kw_raw]

        vec = [0.0] * len(rows)
        if query_vector is not None and self._matrix is not None:
            q = np.asarray(query_vector, dtype=np.float32)
            n = float(np.linalg.norm(q))
            if n and q.shape[0] == self._matrix.shape[1]:
                sims = self._matrix @ (q / n)
                by_passage = dict(zip(self._matrix_rows, sims.tolist(), strict=True))
                vec = [by_passage.get(i, 0.0) for i in rows]

        # Reciprocal-rank fusion of the two rankings.
        fused = [0.0] * len(rows)
        for ranking in (kw, vec):
            if not any(ranking):
                continue
            order = sorted(range(len(ranking)), key=lambda j: ranking[j], reverse=True)
            for rank, j in enumerate(order[:50]):
                if ranking[j] > 0:
                    fused[j] += 1.0 / (60 + rank)
        order = sorted(range(len(fused)), key=lambda j: fused[j], reverse=True)
        return [Hit(self.passages[rows[j]], fused[j], kw[j], vec[j]) for j in order[:k] if fused[j] > 0]

    def match_curated(self, query: str, query_vector: list[float] | None = None) -> CuratedEntry | None:
        """A staff-approved answer when the question is a near match."""
        q = set(tokens(query))
        best, best_score = None, 0.0
        qv = None
        if query_vector is not None:
            arr = np.asarray(query_vector, dtype=np.float32)
            n = float(np.linalg.norm(arr))
            qv = arr / n if n else None
        for entry in self.curated:
            score = 0.0
            if q and entry.tokens:
                score = len(q & entry.tokens) / len(q | entry.tokens)
            if qv is not None and entry.embedding is not None and entry.embedding.shape == qv.shape:
                score = max(score, float(entry.embedding @ qv))
            if score > best_score:
                best, best_score = entry, score
        threshold = 0.86 if qv is not None else 0.6
        return best if best is not None and best_score >= threshold else None
