"""Pydantic v2 schemas for distribution hub management."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.enums import HubType


class HubCreate(BaseModel):
    branch_id: Optional[UUID] = None
    code: str = Field(..., min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(..., min_length=2, max_length=150)
    district: str = Field(..., min_length=2, max_length=100)
    hub_type: HubType
    dock_bays: int = Field(default=4, ge=1, le=500)
    storage_weight_kg: Decimal = Field(..., gt=0, max_digits=12, decimal_places=3)
    storage_volume_cbm: Decimal = Field(..., gt=0, max_digits=12, decimal_places=3)
    latitude: Optional[Decimal] = Field(default=None, ge=-90, le=90, max_digits=9, decimal_places=6)
    longitude: Optional[Decimal] = Field(default=None, ge=-180, le=180, max_digits=9, decimal_places=6)

    @field_validator("name", "district")
    @classmethod
    def _reject_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 non-whitespace characters.")
        return cleaned


class HubUpdate(BaseModel):
    branch_id: Optional[UUID] = None
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    district: Optional[str] = Field(default=None, min_length=2, max_length=100)
    hub_type: Optional[HubType] = None
    dock_bays: Optional[int] = Field(default=None, ge=1, le=500)
    storage_weight_kg: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    storage_volume_cbm: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=3)
    latitude: Optional[Decimal] = Field(default=None, ge=-90, le=90, max_digits=9, decimal_places=6)
    longitude: Optional[Decimal] = Field(default=None, ge=-180, le=180, max_digits=9, decimal_places=6)
    is_active: Optional[bool] = None

    @field_validator("name", "district")
    @classmethod
    def _reject_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 non-whitespace characters.")
        return cleaned


class HubResponse(BaseModel):
    id: UUID
    branch_id: UUID
    branch_name: Optional[str] = None
    code: str
    name: str
    district: str
    hub_type: HubType
    dock_bays: int
    storage_weight_kg: Decimal
    storage_volume_cbm: Decimal
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class HubListResponse(BaseModel):
    items: List[HubResponse]
    total: int
    page: int
    page_size: int
