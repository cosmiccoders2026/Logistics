"""Fleet, maintenance, driver, and vehicle assignment models."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import DriverStatus, VehicleStatus
from app.database.base import Base, BranchScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Vehicle(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "vehicles"
    __table_args__ = (
        Index("ix_vehicles_branch_status", "branch_id", "status"),
        CheckConstraint("max_weight_kg > 0", name="ck_vehicles_max_weight_positive"),
        CheckConstraint("max_volume_cbm > 0", name="ck_vehicles_max_volume_positive"),
    )

    registration_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    body_type: Mapped[str] = mapped_column(String(100), nullable=False)
    max_weight_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    max_volume_cbm: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    status: Mapped[VehicleStatus] = mapped_column(
        SAEnum(VehicleStatus, name="vehicle_status_enum", native_enum=False),
        default=VehicleStatus.AVAILABLE,
        nullable=False,
    )
    last_service_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class VehicleMaintenanceLog(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "vehicle_maintenance_logs"
    __table_args__ = (
        CheckConstraint("cost_amount >= 0", name="ck_vehicle_maintenance_cost_nonneg"),
    )

    vehicle_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    service_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cost_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    odometer_km: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    next_service_due: Mapped[Optional[date]] = mapped_column(Date, nullable=True)


class Driver(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "drivers"
    __table_args__ = (
        Index("ix_drivers_branch_status", "branch_id", "status"),
    )

    user_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    employee_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    license_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    license_expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[DriverStatus] = mapped_column(
        SAEnum(DriverStatus, name="driver_status_enum", native_enum=False),
        default=DriverStatus.AVAILABLE,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class VehicleAssignment(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "vehicle_assignments"
    __table_args__ = (
        Index("ix_vehicle_assignments_active", "vehicle_id", "driver_id", "released_at"),
    )

    vehicle_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    driver_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("drivers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
