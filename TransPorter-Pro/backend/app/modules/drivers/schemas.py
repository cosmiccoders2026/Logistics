"""Pydantic v2 schemas for driver onboarding, compliance, and availability."""

from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.enums import DriverStatus


class DriverCreate(BaseModel):
    branch_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    employee_code: str = Field(..., min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: str = Field(..., min_length=7, max_length=32, pattern=r"^[0-9+() -]+$")
    license_number: str = Field(..., min_length=4, max_length=64, pattern=r"^[A-Za-z0-9 -]+$")
    license_expiry_date: date

    @field_validator("full_name", "license_number", "phone")
    @classmethod
    def _reject_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 non-whitespace characters.")
        return cleaned


class DriverUpdate(BaseModel):
    branch_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=32, pattern=r"^[0-9+() -]+$")
    license_number: Optional[str] = Field(default=None, min_length=4, max_length=64, pattern=r"^[A-Za-z0-9 -]+$")
    license_expiry_date: Optional[date] = None
    status: Optional[DriverStatus] = None
    is_active: Optional[bool] = None

    @field_validator("full_name", "license_number", "phone")
    @classmethod
    def _reject_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 non-whitespace characters.")
        return cleaned


class ActiveVehicleSummary(BaseModel):
    assignment_id: UUID
    vehicle_id: UUID
    vehicle_registration: str
    vehicle_model: str
    assigned_at: datetime


class DriverResponse(BaseModel):
    id: UUID
    branch_id: UUID
    branch_name: Optional[str] = None
    user_id: Optional[UUID] = None
    employee_code: str
    full_name: str
    phone: str
    license_number: str
    license_expiry_date: date
    license_expired: bool
    license_expiring_soon: bool
    status: DriverStatus
    is_active: bool
    active_assignment: Optional[ActiveVehicleSummary] = None
    created_at: datetime
    updated_at: datetime


class DriverListResponse(BaseModel):
    items: List[DriverResponse]
    total: int
    page: int
    page_size: int
