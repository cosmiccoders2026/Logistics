"""Logistics network models: physical district hubs separate from organizational branches."""

from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import CheckConstraint, Enum as SAEnum, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import HubType
from app.database.base import Base, BranchScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Hub(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "hubs"
    __table_args__ = (
        Index("ix_hubs_branch_district", "branch_id", "district"),
        CheckConstraint("dock_bays >= 1", name="ck_hubs_dock_bays_positive"),
        CheckConstraint("storage_weight_kg > 0", name="ck_hubs_storage_weight_positive"),
        CheckConstraint("storage_volume_cbm > 0", name="ck_hubs_storage_volume_positive"),
    )

    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    hub_type: Mapped[HubType] = mapped_column(
        SAEnum(HubType, name="hub_type_enum", native_enum=False),
        nullable=False,
    )
    dock_bays: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    storage_weight_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    storage_volume_cbm: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
