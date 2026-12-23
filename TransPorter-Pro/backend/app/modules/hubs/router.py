"""API v1 routes for distribution hub management."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedContext, get_branch_scope, get_db, require_roles
from app.core.enums import HubType, RoleName
from app.modules.hubs.schemas import HubCreate, HubListResponse, HubResponse, HubUpdate
from app.modules.hubs.service import HubService

router = APIRouter(prefix="/hubs", tags=["Hubs"])

_HUB_READ_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER, RoleName.OPERATIONS_EMPLOYEE]
_HUB_WRITE_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER]


@router.post("", response_model=HubResponse, status_code=status.HTTP_201_CREATED)
def create_hub(
    payload: HubCreate,
    context: AuthenticatedContext = Depends(require_roles(_HUB_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> HubResponse:
    return HubService(db).create_hub(payload, context)


@router.get("", response_model=HubListResponse, status_code=status.HTTP_200_OK)
def list_hubs(
    branch_id: Optional[UUID] = Query(default=None),
    district: Optional[str] = Query(default=None, max_length=100),
    hub_type: Optional[HubType] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    scoped_branch: Optional[UUID] = Depends(get_branch_scope),
    context: AuthenticatedContext = Depends(require_roles(_HUB_READ_ROLES)),
    db: Session = Depends(get_db),
) -> HubListResponse:
    effective_request = branch_id if branch_id is not None else scoped_branch
    return HubService(db).list_hubs(
        context=context,
        requested_branch_id=effective_request,
        district=district,
        hub_type=hub_type,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/{hub_id}", response_model=HubResponse, status_code=status.HTTP_200_OK)
def get_hub(
    hub_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_HUB_READ_ROLES)),
    db: Session = Depends(get_db),
) -> HubResponse:
    return HubService(db).get_hub(hub_id, context)


@router.patch("/{hub_id}", response_model=HubResponse, status_code=status.HTTP_200_OK)
def update_hub(
    hub_id: UUID,
    payload: HubUpdate,
    context: AuthenticatedContext = Depends(require_roles(_HUB_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> HubResponse:
    return HubService(db).update_hub(hub_id, payload, context)


@router.delete("/{hub_id}", response_model=HubResponse, status_code=status.HTTP_200_OK)
def deactivate_hub(
    hub_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_HUB_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> HubResponse:
    """Safely deactivate a distribution hub without deleting linked history."""
    return HubService(db).deactivate_hub(hub_id, context)
