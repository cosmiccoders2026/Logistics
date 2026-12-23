"""Pydantic v2 schemas for user lifecycle, employee invitations, and auth audit events."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.enums import RoleName
from app.core.security import validate_password_policy


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    role: RoleName
    branch_id: Optional[UUID] = None

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        return validate_password_policy(v)


class UserInviteCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=32)
    role: RoleName
    branch_id: Optional[UUID] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=32)
    role: Optional[RoleName] = None
    branch_id: Optional[UUID] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    role: RoleName
    branch_id: Optional[UUID] = None
    branch_name: Optional[str] = None
    is_active: bool
    mfa_enabled: bool = False
    last_login_at: Optional[datetime] = None
    locked_until: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class UserInviteResponse(BaseModel):
    user: UserResponse
    email_sent: bool
    delivery_status: str


class UserListResponse(BaseModel):
    items: List[UserResponse]
    total: int
    page: int
    page_size: int


class AuditEventResponse(BaseModel):
    id: UUID
    event_type: str
    outcome: str
    email_masked: Optional[str] = None
    ip_address: Optional[str] = None
    reason: Optional[str] = None
    actor_user_id: Optional[UUID] = None
    occurred_at: datetime


class AuditEventListResponse(BaseModel):
    items: List[AuditEventResponse]
    total: int
