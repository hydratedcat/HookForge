"""
SQLAlchemy ORM model for the events table.

Each row represents one async GenAI processing task and tracks its full
lifecycle: PENDING → PROCESSING → SUCCESS | FAILED.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Text, Integer, DateTime, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped


class Base(DeclarativeBase):
    pass


class Event(Base):
    """
    Represents a single async task submitted via POST /api/v1/tasks.

    status values:
        PENDING     — task created, queued in Redis, not yet picked up
        PROCESSING  — Celery worker has pulled and is actively processing
        SUCCESS     — LLM call succeeded, webhook delivered
        FAILED      — exhausted all retries; last_error contains reason
    """

    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique task identifier returned to the client on creation",
    )
    text_input: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Raw text submitted by the client for LLM processing",
    )
    webhook_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="URL where the processed result will be POSTed",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        comment="Current lifecycle status of the task",
    )
    result: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured JSON extracted by the LLM (null until SUCCESS)",
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="Number of Celery retry attempts made so far",
    )
    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Last exception message — populated on FAILED status",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="Timestamp when the task was first submitted",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="Timestamp of the most recent status transition",
    )

    def __repr__(self) -> str:
        return f"<Event id={self.id} status={self.status}>"
