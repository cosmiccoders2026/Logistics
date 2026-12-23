"""Domain enums shared across ORM models, Pydantic schemas, and services."""

from enum import Enum


class RoleName(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    BRANCH_MANAGER = "BRANCH_MANAGER"
    OPERATIONS_EMPLOYEE = "OPERATIONS_EMPLOYEE"
    DRIVER = "DRIVER"
    CUSTOMER = "CUSTOMER"


class BranchStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class HubType(str, Enum):
    CROSS_DOCK = "CROSS_DOCK"
    SORTING_HUB = "SORTING_HUB"
    RELAY_DEPOT = "RELAY_DEPOT"
    WAREHOUSE = "WAREHOUSE"
    PORT_STAGING = "PORT_STAGING"


class VehicleStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    ASSIGNED = "ASSIGNED"
    ON_TRIP = "ON_TRIP"
    MAINTENANCE = "MAINTENANCE"
    INACTIVE = "INACTIVE"


class DriverStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    ASSIGNED = "ASSIGNED"
    ON_TRIP = "ON_TRIP"
    OFF_DUTY = "OFF_DUTY"
    INACTIVE = "INACTIVE"


class LoadType(str, Enum):
    FTL = "FTL"
    PTL = "PTL"


class ShipmentStatus(str, Enum):
    CREATED = "CREATED"
    PICKUP_SCHEDULED = "PICKUP_SCHEDULED"
    VEHICLE_ASSIGNED = "VEHICLE_ASSIGNED"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    DELAYED = "DELAYED"
    CANCELLED = "CANCELLED"


class TripStatus(str, Enum):
    PLANNED = "PLANNED"
    DISPATCHED = "DISPATCHED"
    IN_TRANSIT = "IN_TRANSIT"
    DELAYED = "DELAYED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class StopType(str, Enum):
    PICKUP = "PICKUP"
    HUB_TRANSFER = "HUB_TRANSFER"
    DELIVERY = "DELIVERY"


class InvoiceStatus(str, Enum):
    DRAFT = "DRAFT"
    ISSUED = "ISSUED"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"


class ExpenseCategory(str, Enum):
    FUEL = "FUEL"
    TOLL = "TOLL"
    LOADING = "LOADING"
    UNLOADING = "UNLOADING"
    MAINTENANCE = "MAINTENANCE"
    DRIVER_ALLOWANCE = "DRIVER_ALLOWANCE"
    OTHER = "OTHER"


class OptimizationStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    APPROVED = "APPROVED"


class NotificationChannel(str, Enum):
    IN_APP = "IN_APP"
    EMAIL = "EMAIL"
    SMS = "SMS"
    WEBHOOK = "WEBHOOK"


class NotificationStatus(str, Enum):
    QUEUED = "QUEUED"
    SENT = "SENT"
    FAILED = "FAILED"
    READ = "READ"
