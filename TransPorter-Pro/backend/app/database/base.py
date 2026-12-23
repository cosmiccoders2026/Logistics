"""Declarative SQLAlchemy base class and reusable ORM mixins.

Uses SQLAlchemy 2.x portable Uuid(as_uuid=True) so PostgreSQL uses native UUID
columns while isolated test suites can also execute cleanly on SQLite.
"""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Root declarative base imported by Alembic and all domain ORM models."""


class UUIDPrimaryKeyMixin:
    """Provides a UUID v4 primary key."""

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )


class TimestampMixin:
    """Provides timezone-aware UTC created_at and updated_at audit columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class BranchScopedMixin:
    """Standard foreign key column enforcing branch-level data isolation."""

    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("branches.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
