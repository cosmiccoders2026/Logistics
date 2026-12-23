"""Pydantic v2 schemas for branch management and branch performance summaries."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.core.enums import BranchStatus


class BranchCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=16, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(..., min_length=2, max_length=100)
    region: str = Field(..., min_length=2, max_length=100)
    address: str = Field(..., min_length=5, max_length=500)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[EmailStr] = None


class BranchUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    region: Optional[str] = Field(default=None, min_length=2, max_length=100)
    address: Optional[str] = Field(default=None, min_length=5, max_length=500)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[EmailStr] = None
    status: Optional[BranchStatus] = None


class BranchResponse(BaseModel):
    id: UUID
    code: str
    name: str
    region: str
    address: str
    phone: Optional[str] = None
    email: Optional[str] = None
    status: BranchStatus
    created_at: datetime
    updated_at: datetime


class BranchListResponse(BaseModel):
    items: List[BranchResponse]
    total: int


class BranchPerformanceResponse(BaseModel):
    branch_id: UUID
    branch_code: str
    branch_name: str
    total_vehicles: int
    available_vehicles: int
    active_drivers: int
    total_shipments: int
    delivered_shipments: int
    delayed_shipments: int
    active_trips: int
    total_invoiced_revenue: Decimal
    total_expenses: Decimal
    weight_capacity_utilization_pct: float
    volume_capacity_utilization_pct: float
