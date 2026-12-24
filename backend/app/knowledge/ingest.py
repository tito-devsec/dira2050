"""Turn an uploaded document (PDF / TXT / MD) into searchable passages.

Page labels follow the printed page numbers: `page_offset` is subtracted from
the PDF page index (e.g. offset 3 when PDF page 10 shows "7" at the bottom).
For text files, lines such as "=== uk. 12 ===" or "[[page 12]]" start a page.
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import utcnow
from ..db.models import Chunk, Document
from .index import to_blob

log = logging.getLogger("sauti.ingest")

TARGET_CHARS = 900
MAX_CHARS = 1300
OVERLAP_SENTENCES = 1
PAGE_MARKER = re.compile(
    r"^\s*(?:={2,}|\[\[)?\s*(?:uk\.?|ukurasa|page|p\.)\s*([0-9ivxlcdm]+(?:\s*[–-]\s*[0-9ivxlcdm]+)?)\s*(?:={2,}|\]\])?\s*$",
    re.I,
)
HEADING = re.compile(r"^(?:\d+(?:\.\d+){0,3}\s+\S.{2,90}|[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9 ,:;'’\-–()]{4,90})$")


@dataclass(slots=True)
class PageText:
    label: str | None
    text: str


@dataclass(slots=True)
class ChunkDraft:
    page_label: str | None
    heading: str | None
    text: str


class IngestError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_pages(data: bytes, filename: str, *, page_offset: int = 0) -> list[PageText]:
    name = filename.lower()
    if name.endswith(".pdf"):
        return _pdf_pages(data, page_offset)
    if name.endswith((".txt", ".md", ".markdown")):
        return _text_pages(data.decode("utf-8", errors="replace"))
    raise IngestError("Aina ya faili haikubaliki. Tumia PDF, TXT au MD.")


def _pdf_pages(data: bytes, page_offset: int) -> list[PageText]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        raise IngestError(f"PDF haikusomeka: {exc}") from exc
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            text = ""
        number = i - page_offset
        pages.append(PageText(label=str(number) if number >= 1 else None, text=text))
    return pages


def _text_pages(text: str) -> list[PageText]:
    text = text.replace("\r\n", "\n")
    if "\f" in text:
        return [PageText(label=str(i), text=t) for i, t in enumerate(text.split("\f"), start=1)]
    pages: list[PageText] = []
    label: str | None = None
    buf: list[str] = []
    for line in text.split("\n"):
        m = PAGE_MARKER.match(line)
        if m:
            if buf and "".join(buf).strip():
                pages.append(PageText(label, "\n".join(buf)))
            label, buf = m.group(1), []
        else:
            buf.append(line)
    if buf and "".join(buf).strip():
        pages.append(PageText(label, "\n".join(buf)))
    return pages


def page_quality(text: str) -> float:
    """Share of words that look like broken font extraction (0 = clean)."""
    words = re.findall(r"\S+", text)
    if not words:
        return 0.0
    bad = sum(1 for w in words if "\ufffd" in w or re.search(r"[A-Za-z][\\\]\[\^`{|}~][A-Za-z]", w) or re.fullmatch(r"[A-Z]{2,}[a-z]?[A-Z]{2,}\S*", w))
    return bad / len(words)


def _clean(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # hyphenated line breaks
    lines = [ln.strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln and not re.fullmatch(r"[ivxlcdm\d]{1,4}", ln, re.I)]  # bare page numbers
    paragraphs, current = [], []
    for ln in lines:
        current.append(ln)
        if re.search(r"[.!?:;”\"]$", ln) or HEADING.match(ln) or ln.startswith(("•", "-", "–")):
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\n".join(re.sub(r"\s{2,}", " ", p) for p in paragraphs)


def _sentences(paragraph: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9“\"(])", paragraph)
    return [p.strip() for p in parts if p.strip()]


def chunk_pages(pages: list[PageText]) -> list[ChunkDraft]:
    chunks: list[ChunkDraft] = []
    heading: str | None = None
    for page in pages:
        cleaned = _clean(page.text)
        if not cleaned.strip():
            continue
        buf: list[str] = []
        size = 0
        for para in cleaned.split("\n"):
            if HEADING.match(para) and len(para) < 100:
                if buf:
                    chunks.append(ChunkDraft(page.label, heading, " ".join(buf)))
                    buf, size = [], 0
                heading = para.strip().rstrip(":")
                continue
            for sentence in _sentences(para) if len(para) > MAX_CHARS else [para]:
                if size + len(sentence) > TARGET_CHARS and buf:
                    chunks.append(ChunkDraft(page.label, heading, " ".join(buf)))
                    tail = buf[-OVERLAP_SENTENCES:] if len(buf[-1]) < 300 else []
                    buf, size = list(tail), sum(len(s) for s in tail)
                buf.append(sentence)
                size += len(sentence) + 1
        if buf:
            chunks.append(ChunkDraft(page.label, heading, " ".join(buf)))
    return [c for c in chunks if len(c.text) >= 40]


async def create_document(session: AsyncSession, *, data: bytes, filename: str, title: str, short_title: str,
                          language: str = "sw", page_offset: int = 0, source_url: str | None = None,
                          uploaded_by: str | None = None, approve: bool = False, is_seed: bool = False) -> Document:
    digest = sha256(data)
    existing = (await session.execute(select(Document).where(Document.sha256 == digest))).scalar_one_or_none()
    if existing:
        raise IngestError(f"Hati hii tayari ipo: “{existing.title}” (#{existing.id}).")
    pages = extract_pages(data, filename, page_offset=page_offset)
    drafts = chunk_pages(pages)
    if not drafts:
        raise IngestError("Hakuna maandishi yaliyopatikana kwenye hati hii (huenda ni picha tu).")

    noisy = [p.label or "?" for p in pages if p.text.strip() and page_quality(p.text) > 0.12]
    quality = None
    if noisy:
        quality = (f"Kurasa {len(noisy)} zina maandishi yaliyoharibika ({', '.join(noisy[:8])}"
                   f"{'…' if len(noisy) > 8 else ''}). Pakia toleo la maandishi (TXT) kwa usahihi zaidi.")

    doc = Document(
        title=title.strip(), short_title=short_title.strip(), language=language, source_url=source_url,
        file_name=filename, sha256=digest, page_offset=page_offset, page_count=len(pages),
        chunk_count=len(drafts), quality_note=quality, uploaded_by=uploaded_by, is_seed=is_seed,
        status="approved" if approve else "pending",
    )
    if approve:
        doc.approved_by, doc.approved_at = uploaded_by, utcnow()
    session.add(doc)
    await session.flush()
    for i, d in enumerate(drafts):
        session.add(Chunk(document_id=doc.id, ordinal=i, page_label=d.page_label, heading=(d.heading or None) and d.heading[:200],
                          text=d.text))
    await session.flush()
    log.info("document #%s ingested: %s pages, %s chunks", doc.id, len(pages), len(drafts))
    return doc


async def embed_missing(session: AsyncSession, provider, *, batch_size: int = 64) -> int:  # noqa: ANN001
    """Compute embeddings for every passage that has none (approved or pending docs)."""
    if not getattr(provider, "supports_embeddings", False):
        return 0
    model = getattr(provider, "embedding_model", provider.name)
    rows = (
        await session.execute(
            select(Chunk).join(Document).where(Document.status.in_(["approved", "pending"]), Chunk.embedding.is_(None)).order_by(Chunk.id)
        )
    ).scalars().all()
    done = 0
    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        vectors = await provider.embed([f"{c.heading or ''}\n{c.text}".strip() for c in batch])
        for chunk, vector in zip(batch, vectors, strict=True):
            chunk.embedding = to_blob(vector)
            chunk.embedding_model = model
        done += len(batch)
        await session.flush()
    if done:
        docs = (await session.execute(select(Document).where(Document.status.in_(["approved", "pending"])))).scalars().all()
        for d in docs:
            d.updated_at = utcnow()
    return done
