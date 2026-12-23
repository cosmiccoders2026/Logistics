"""API v1 routes for user management, invitations, activation, session revocation, and audits."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    AuthenticatedContext,
    get_branch_scope,
    get_db,
    require_roles,
)
from app.core.enums import RoleName
from app.core.rate_limit import get_client_ip, get_user_agent
from app.modules.auth.schemas import MessageResponse
from app.modules.users.schemas import (
    AuditEventListResponse,
    UserCreate,
    UserInviteCreate,
    UserInviteResponse,
    UserListResponse,
    UserResponse,
    UserUpdate,
)
from app.modules.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserResponse:
    return UserService(db).create_user(
        payload,
        context,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post("/invite", response_model=UserInviteResponse, status_code=status.HTTP_201_CREATED)
def invite_user(
    payload: UserInviteCreate,
    request: Request,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserInviteResponse:
    """Invite a new employee without assigning a plaintext password."""
    return UserService(db).invite_user(
        payload,
        context,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.get("", response_model=UserListResponse, status_code=status.HTTP_200_OK)
def list_users(
    branch_id: Optional[UUID] = Query(default=None),
    role: Optional[RoleName] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    scoped_branch: Optional[UUID] = Depends(get_branch_scope),
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserListResponse:
    effective_request = branch_id if branch_id is not None else scoped_branch
    return UserService(db).list_users(
        context,
        requested_branch_id=effective_request,
        role=role,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_user(
    user_id: UUID,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserResponse:
    return UserService(db).get_user(user_id, context)


@router.patch("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    request: Request,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserResponse:
    return UserService(db).update_user(
        user_id,
        payload,
        context,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.delete("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
def deactivate_user(
    user_id: UUID,
    request: Request,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Safely deactivate a user and revoke all active sessions and refresh tokens."""
    return UserService(db).deactivate_user(
        user_id,
        context,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post("/{user_id}/activate", response_model=UserResponse, status_code=status.HTTP_200_OK)
def activate_user(
    user_id: UUID,
    request: Request,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Reactivate a deactivated user account and clear any temporary login lockout."""
    return UserService(db).activate_user(
        user_id,
        context,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post("/{user_id}/revoke-sessions", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def revoke_user_sessions(
    user_id: UUID,
    request: Request,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Force-revoke all active sessions and refresh tokens for the specified user."""
    UserService(db).revoke_user_sessions(
        user_id,
        context,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="All active sessions for this user have been revoked.")


@router.get("/{user_id}/audit-events", response_model=AuditEventListResponse, status_code=status.HTTP_200_OK)
def list_user_audit_events(
    user_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER])),
    db: Session = Depends(get_db),
) -> AuditEventListResponse:
    """List recent authentication audit events for the specified user."""
    return UserService(db).list_user_audit_events(user_id, context, limit=limit)
