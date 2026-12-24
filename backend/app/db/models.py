"""SQL schema for Sauti 2050 (users, messages, knowledge, polls, tracker, admin)."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import AUTOINC, Base, UTCDateTime, utcnow


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow, nullable=False)


# --------------------------------------------------------------------- users


class User(TimestampMixin, Base):
    """A WhatsApp user. Identified by BSUID (business-scoped user ID) and/or wa_id (phone)."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint("bsuid IS NOT NULL OR wa_id IS NOT NULL", name="has_identity"), AUTOINC)

    id: Mapped[int] = mapped_column(primary_key=True)
    bsuid: Mapped[str | None] = mapped_column(String(160), unique=True)
    parent_bsuid: Mapped[str | None] = mapped_column(String(160))
    wa_id: Mapped[str | None] = mapped_column(String(32), unique=True)
    username: Mapped[str | None] = mapped_column(String(64))
    display_name: Mapped[str | None] = mapped_column(String(120))
    language: Mapped[str] = mapped_column(String(8), default="sw", nullable=False)

    region_code: Mapped[str | None] = mapped_column(String(24))
    age_group: Mapped[str | None] = mapped_column(String(16))
    consent: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)  # pending|granted|declined
    consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    consent_version: Mapped[str | None] = mapped_column(String(16))
    reminders_opt_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    state: Mapped[str] = mapped_column(String(32), default="new", nullable=False)
    state_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    last_inbound_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_outbound_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    ai_questions_date: Mapped[date | None] = mapped_column(Date)
    ai_questions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_test: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def first_name(self) -> str | None:
        if not self.display_name:
            return None
        token = self.display_name.strip().split()[0]
        cleaned = "".join(ch for ch in token if ch.isalpha() or ch in "-'")
        if len(cleaned) < 2 or len(cleaned) > 20:
            return None
        return cleaned[:1].upper() + cleaned[1:]


# ------------------------------------------------------------------ messages


class InboundMessage(Base):
    __tablename__ = "inbound_messages"
    __table_args__ = (Index("ix_inbound_user_status", "user_id", "status"), AUTOINC)

    id: Mapped[int] = mapped_column(primary_key=True)
    wamid: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    msg_type: Mapped[str] = mapped_column(String(24), nullable=False)
    text: Mapped[str | None] = mapped_column(Text)
    reply_id: Mapped[str | None] = mapped_column(String(200))
    context_wamid: Mapped[str | None] = mapped_column(String(160))
    raw: Mapped[dict | None] = mapped_column(JSON)
    wa_timestamp: Mapped[datetime | None] = mapped_column(UTCDateTime)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)  # pending|processing|done|ignored|failed
    processing_started_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    processed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    error: Mapped[str | None] = mapped_column(Text)


class OutboundMessage(Base):
    __tablename__ = "outbound_messages"
    __table_args__ = (Index("ix_outbound_user_created", "user_id", "created_at"), AUTOINC)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wamid: Mapped[str | None] = mapped_column(String(160), unique=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)  # text|buttons|list|image|template
    body: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict | None] = mapped_column(JSON)
    reply_to_wamid: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(16), default="sent", nullable=False)  # sent|delivered|read|failed
    error: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    read_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    failed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


# ----------------------------------------------------------------- knowledge


class Document(TimestampMixin, Base):
    """An official document (Dira 2050, FYDP IV ...) that Dira AI may quote once approved."""

    __tablename__ = "documents"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    short_title: Mapped[str] = mapped_column(String(60), nullable=False)  # used in citations
    language: Mapped[str] = mapped_column(String(8), default="sw", nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500))
    file_name: Mapped[str | None] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    page_offset: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)  # pending|approved|rejected|archived
    is_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quality_note: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    uploaded_by: Mapped[str | None] = mapped_column(String(64))
    approved_by: Mapped[str | None] = mapped_column(String(64))
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    chunks: Mapped[list[Chunk]] = relationship(
        back_populates="document", cascade="all, delete-orphan", passive_deletes=True
    )


class Chunk(Base):
    """A searchable passage of a document, with an optional embedding vector."""

    __tablename__ = "chunks"
    __table_args__ = (UniqueConstraint("document_id", "ordinal", name="doc_ordinal"), AUTOINC)

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    page_label: Mapped[str | None] = mapped_column(String(24))
    heading: Mapped[str | None] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary)
    embedding_model: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    document: Mapped[Document] = relationship(back_populates="chunks")


class QALog(Base):
    """Every Dira AI question and answer, for staff review."""

    __tablename__ = "qa_logs"
    __table_args__ = (Index("ix_qa_review_created", "review_status", "created_at"), AUTOINC)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))  # None for web visitors
    channel: Mapped[str] = mapped_column(String(12), default="whatsapp", server_default="whatsapp", nullable=False)  # whatsapp|web
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    parts: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    sources: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    outcome: Mapped[str] = mapped_column(String(20), nullable=False)  # answered|no_info|off_topic|curated|refused|error
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    model: Mapped[str | None] = mapped_column(String(80))
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    review_status: Mapped[str] = mapped_column(String(16), default="unreviewed", nullable=False)
    review_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[str | None] = mapped_column(String(64))
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False, index=True)


class CuratedAnswer(TimestampMixin, Base):
    """A staff-approved answer, reused whenever a question closely matches."""

    __tablename__ = "curated_answers"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    source_note: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16), default="approved", nullable=False)  # approved|archived
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary)
    times_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(64))


# --------------------------------------------------------------------- polls


class Poll(TimestampMixin, Base):
    __tablename__ = "polls"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list] = mapped_column(JSON, nullable=False)  # [{"id": "a", "label": "Kilimo"}]
    status: Mapped[str] = mapped_column(String(16), default="draft", nullable=False)  # draft|approved|active|closed
    created_by: Mapped[str | None] = mapped_column(String(64))
    approved_by: Mapped[str | None] = mapped_column(String(64))
    activated_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    def option_label(self, option_id: str) -> str | None:
        for opt in self.options:
            if opt.get("id") == option_id:
                return opt.get("label")
        return None


class PollVote(Base):
    __tablename__ = "poll_votes"
    __table_args__ = (UniqueConstraint("poll_id", "user_id", name="one_vote"), AUTOINC)

    id: Mapped[int] = mapped_column(primary_key=True)
    poll_id: Mapped[int] = mapped_column(ForeignKey("polls.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    option_id: Mapped[str] = mapped_column(String(16), nullable=False)
    region_code: Mapped[str | None] = mapped_column(String(24))
    age_group: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class ReminderRun(Base):
    __tablename__ = "reminder_runs"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    run_key: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    poll_id: Mapped[int | None] = mapped_column(ForeignKey("polls.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(16), default="running", nullable=False)
    sent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_by: Mapped[str | None] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


# ------------------------------------------------------------------- tracker


class Sector(Base):
    """A Dira Tracker sector: key figures plus an optional designer chart."""

    __tablename__ = "sectors"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    emoji: Mapped[str] = mapped_column(String(8), default="📈", nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    figures: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{"value","label","source"}]
    source_note: Mapped[str | None] = mapped_column(String(200))
    chart_path: Mapped[str | None] = mapped_column(String(300))  # uploaded chart (relative to media dir)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow, nullable=False)


class MediaAsset(Base):
    """A local image file and its cached WhatsApp media id (valid ~30 days)."""

    __tablename__ = "media_assets"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    path: Mapped[str] = mapped_column(String(300), nullable=False)  # relative to media dir
    mime: Mapped[str] = mapped_column(String(40), nullable=False)
    meta_media_id: Mapped[str | None] = mapped_column(String(120))
    uploaded_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


# --------------------------------------------------------------------- admin


class AdminUser(Base):
    __tablename__ = "admin_users"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), default="staff", nullable=False)  # admin|staff
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(60))
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class SimEvent(Base):
    """Events shown in the admin WhatsApp simulator (ticks, typing, messages)."""

    __tablename__ = "sim_events"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    sim_user: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # in|out|read|typing
    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class Metric(Base):
    """Small counters for the dashboard (e.g. reply latency)."""

    __tablename__ = "metrics"
    __table_args__ = AUTOINC

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False, index=True)
