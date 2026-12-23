"""GPS telemetry and ETA snapshot models."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, BranchScopedMixin, UUIDPrimaryKeyMixin


class GPSTelemetry(UUIDPrimaryKeyMixin, BranchScopedMixin, Base):
    __tablename__ = "gps_telemetry"
    __table_args__ = (
        Index("ix_gps_telemetry_trip_recorded", "trip_id", "recorded_at"),
        Index("ix_gps_telemetry_vehicle_recorded", "vehicle_id", "recorded_at"),
        Index("ix_gps_telemetry_recorded_at", "recorded_at"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    vehicle_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    speed_kmph: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    heading_deg: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ETASnapshot(UUIDPrimaryKeyMixin, BranchScopedMixin, Base):
    __tablename__ = "eta_snapshots"
    __table_args__ = (
        Index("ix_eta_snapshots_trip_computed", "trip_id", "computed_at"),
        Index("ix_eta_snapshots_computed_at", "computed_at"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    estimated_arrival_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    travel_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    handling_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    buffer_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_delayed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    provider_name: Mapped[str] = mapped_column(String(64), default="osrm", nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
