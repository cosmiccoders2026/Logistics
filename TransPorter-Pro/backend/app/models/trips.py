"""Trip, ordered stop sequence, and multi-leg trip_shipments join models."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import StopType, TripStatus
from app.database.base import Base, BranchScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Trip(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "trips"
    __table_args__ = (
        Index("ix_trips_branch_status", "branch_id", "status"),
        Index("ix_trips_branch_created", "branch_id", "created_at"),
        Index("ix_trips_status", "status"),
    )

    trip_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    vehicle_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    driver_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("drivers.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    corridor_label: Mapped[str] = mapped_column(String(220), nullable=False)
    status: Mapped[TripStatus] = mapped_column(
        SAEnum(TripStatus, name="trip_status_enum", native_enum=False),
        default=TripStatus.PLANNED,
        nullable=False,
    )
    planned_distance_km: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    loaded_weight_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"), nullable=False)
    loaded_volume_cbm: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"), nullable=False)
    scheduled_departure_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_departure_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    estimated_arrival_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class TripStop(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "trip_stops"
    __table_args__ = (
        UniqueConstraint("trip_id", "sequence_order", name="uq_trip_stop_sequence"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    hub_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("hubs.id", ondelete="SET NULL"),
        nullable=True,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    stop_type: Mapped[StopType] = mapped_column(
        SAEnum(StopType, name="stop_type_enum", native_enum=False),
        nullable=False,
    )
    location_name: Mapped[str] = mapped_column(String(180), nullable=False)
    planned_arrival_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_arrival_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    loading_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class TripShipment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Associates shipments with trips across one or more transport legs."""

    __tablename__ = "trip_shipments"
    __table_args__ = (
        UniqueConstraint("trip_id", "shipment_id", name="uq_trip_shipment_pair"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    shipment_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("shipments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    leg_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    allocated_weight_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    allocated_volume_cbm: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    allocated_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
