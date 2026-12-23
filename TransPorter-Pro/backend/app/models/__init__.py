"""Exports all SQLAlchemy ORM models so Alembic discovers every table on Base.metadata."""

from app.models.finance import Expense, Invoice, InvoiceLineItem, Payment, RateCard
from app.models.fleet import Driver, Vehicle, VehicleAssignment, VehicleMaintenanceLog
from app.models.identity import (
    AuthAuditEvent,
    Branch,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
    UserSession,
)
from app.models.network import Hub
from app.models.notifications import Notification, NotificationPreference
from app.models.optimization import OptimizationJob
from app.models.shipments import DeliveryProof, Shipment, ShipmentEvent
from app.models.tracking import ETASnapshot, GPSTelemetry
from app.models.trips import Trip, TripShipment, TripStop

__all__ = [
    "Role",
    "Branch",
    "User",
    "UserSession",
    "RefreshToken",
    "PasswordResetToken",
    "AuthAuditEvent",
    "Hub",
    "Vehicle",
    "VehicleMaintenanceLog",
    "Driver",
    "VehicleAssignment",
    "Shipment",
    "ShipmentEvent",
    "DeliveryProof",
    "Trip",
    "TripStop",
    "TripShipment",
    "GPSTelemetry",
    "ETASnapshot",
    "RateCard",
    "Invoice",
    "InvoiceLineItem",
    "Payment",
    "Expense",
    "OptimizationJob",
    "Notification",
    "NotificationPreference",
]
