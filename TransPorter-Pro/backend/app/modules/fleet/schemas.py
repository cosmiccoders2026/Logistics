"""Pydantic v2 schemas for fleet vehicles, maintenance logs, and driver assignments."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.enums import VehicleStatus


class VehicleCreate(BaseModel):
    branch_id: Optional[UUID] = None
    registration_number: str = Field(..., min_length=4, max_length=32, pattern=r"^[A-Za-z0-9 -]+$")
    model: str = Field(..., min_length=2, max_length=120)
    body_type: str = Field(..., min_length=2, max_length=100)
    max_weight_kg: Decimal = Field(..., gt=0, max_digits=12, decimal_places=3)
    max_volume_cbm: Decimal = Field(..., gt=0, max_digits=12, decimal_places=3)
    last_service_date: Optional[date] = None

    @field_validator("registration_number", "model", "body_type")
    @classmethod
    def _reject_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 non-whitespace characters.")
        return cleaned


class VehicleUpdate(BaseModel):
    branch_id: Optional[UUID] = None
    model: Optional[str] = Field(default=None, min_length=2, max_length=120)
    body_type: Optional[str] = Field(default=None, min_length=2, max_length=100)
    max_weight_kg: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    max_volume_cbm: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    status: Optional[VehicleStatus] = None
    last_service_date: Optional[date] = None
    is_active: Optional[bool] = None

    @field_validator("model", "body_type")
    @classmethod
    def _reject_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 non-whitespace characters.")
        return cleaned


class ActiveAssignmentSummary(BaseModel):
    assignment_id: UUID
    driver_id: UUID
    driver_name: str
    driver_employee_code: str
    assigned_at: datetime


class VehicleResponse(BaseModel):
    id: UUID
    branch_id: UUID
    branch_name: Optional[str] = None
    registration_number: str
    model: str
    body_type: str
    max_weight_kg: Decimal
    max_volume_cbm: Decimal
    status: VehicleStatus
    last_service_date: Optional[date] = None
    is_active: bool
    active_assignment: Optional[ActiveAssignmentSummary] = None
    created_at: datetime
    updated_at: datetime


class VehicleListResponse(BaseModel):
    items: List[VehicleResponse]
    total: int
    page: int
    page_size: int


class MaintenanceLogCreate(BaseModel):
    service_date: date
    description: str = Field(..., min_length=3, max_length=2000)
    cost_amount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=14, decimal_places=2)
    odometer_km: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    next_service_due: Optional[date] = None
    mark_in_maintenance: bool = False

    @field_validator("description")
    @classmethod
    def _reject_blank_desc(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 3:
            raise ValueError("Description must contain at least 3 non-whitespace characters.")
        return cleaned


class MaintenanceLogResponse(BaseModel):
    id: UUID
    branch_id: UUID
    vehicle_id: UUID
    service_date: date
    description: str
    cost_amount: Decimal
    odometer_km: Optional[Decimal] = None
    next_service_due: Optional[date] = None
    created_at: datetime


class MaintenanceLogListResponse(BaseModel):
    items: List[MaintenanceLogResponse]
    total: int


class VehicleAssignmentCreate(BaseModel):
    driver_id: UUID
    notes: Optional[str] = Field(default=None, max_length=1000)


class VehicleAssignmentRelease(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=1000)


class VehicleAssignmentResponse(BaseModel):
    id: UUID
    branch_id: UUID
    vehicle_id: UUID
    vehicle_registration: Optional[str] = None
    driver_id: UUID
    driver_name: Optional[str] = None
    driver_employee_code: Optional[str] = None
    assigned_at: datetime
    released_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class VehicleAssignmentListResponse(BaseModel):
    items: List[VehicleAssignmentResponse]
    total: int
