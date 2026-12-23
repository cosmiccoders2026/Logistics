"""Shipment, append-only event history, and proof-of-delivery models."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Enum as SAEnum, ForeignKey, Index, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import LoadType, ShipmentStatus
from app.database.base import Base, BranchScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Shipment(UUIDPrimaryKeyMixin, BranchScopedMixin, TimestampMixin, Base):
    __tablename__ = "shipments"
    __table_args__ = (
        Index("ix_shipments_branch_status", "branch_id", "status"),
        Index("ix_shipments_branch_created", "branch_id", "created_at"),
        Index("ix_shipments_customer_status", "customer_user_id", "status"),
        Index("ix_shipments_status", "status"),
        CheckConstraint("weight_kg > 0", name="ck_shipments_weight_positive"),
        CheckConstraint("volume_cbm > 0", name="ck_shipments_volume_positive"),
        CheckConstraint("declared_value >= 0", name="ck_shipments_declared_value_nonneg"),
    )

    tracking_id: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_user_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    customer_name: Mapped[str] = mapped_column(String(180), nullable=False)
    origin_branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("branches.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    destination_branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("branches.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    routing_hub_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("hubs.id", ondelete="SET NULL"),
        nullable=True,
    )
    pickup_address: Mapped[str] = mapped_column(Text, nullable=False)
    destination_address: Mapped[str] = mapped_column(Text, nullable=False)
    load_type: Mapped[LoadType] = mapped_column(
        SAEnum(LoadType, name="load_type_enum", native_enum=False),
        nullable=False,
    )
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    volume_cbm: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    declared_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    status: Mapped[ShipmentStatus] = mapped_column(
        SAEnum(ShipmentStatus, name="shipment_status_enum", native_enum=False),
        default=ShipmentStatus.CREATED,
        nullable=False,
    )
    estimated_delivery_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ShipmentEvent(UUIDPrimaryKeyMixin, Base):
    """Append-only shipment lifecycle history."""

    __tablename__ = "shipment_events"
    __table_args__ = (
        Index("ix_shipment_events_shipment_time", "shipment_id", "occurred_at"),
    )

    shipment_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("shipments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_status: Mapped[Optional[ShipmentStatus]] = mapped_column(
        SAEnum(ShipmentStatus, name="shipment_event_from_enum", native_enum=False),
        nullable=True,
    )
    to_status: Mapped[ShipmentStatus] = mapped_column(
        SAEnum(ShipmentStatus, name="shipment_event_to_enum", native_enum=False),
        nullable=False,
    )
    actor_user_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    location_label: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DeliveryProof(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "delivery_proofs"

    shipment_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("shipments.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    recipient_name: Mapped[str] = mapped_column(String(150), nullable=False)
    signature_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    photo_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
