"""Optimization job audit and result persistence model."""

from typing import Optional
from uuid import UUID

from sqlalchemy import Enum as SAEnum, ForeignKey, JSON, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import OptimizationStatus
from app.database.base import Base, BranchScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class OptimizationJob(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "optimization_jobs"

    requested_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    algorithm_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[OptimizationStatus] = mapped_column(
        SAEnum(OptimizationStatus, name="optimization_status_enum", native_enum=False),
        default=OptimizationStatus.PENDING,
        nullable=False,
        index=True,
    )
    input_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    result_payload: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
