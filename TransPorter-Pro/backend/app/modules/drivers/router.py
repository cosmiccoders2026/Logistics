"""API v1 routes for driver profiles, license compliance, and availability."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedContext, get_branch_scope, get_db, require_roles
from app.core.enums import DriverStatus, RoleName
from app.modules.drivers.schemas import DriverCreate, DriverListResponse, DriverResponse, DriverUpdate
from app.modules.drivers.service import DriverService

router = APIRouter(prefix="/drivers", tags=["Drivers"])

_DRIVER_LIST_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER, RoleName.OPERATIONS_EMPLOYEE]
_DRIVER_DETAIL_ROLES = [
    RoleName.SUPER_ADMIN,
    RoleName.BRANCH_MANAGER,
    RoleName.OPERATIONS_EMPLOYEE,
    RoleName.DRIVER,
]
_DRIVER_WRITE_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER]


@router.post("", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
def create_driver(
    payload: DriverCreate,
    context: AuthenticatedContext = Depends(require_roles(_DRIVER_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> DriverResponse:
    return DriverService(db).create_driver(payload, context)


@router.get("", response_model=DriverListResponse, status_code=status.HTTP_200_OK)
def list_drivers(
    branch_id: Optional[UUID] = Query(default=None),
    driver_status: Optional[DriverStatus] = Query(default=None, alias="status"),
    is_active: Optional[bool] = Query(default=None),
    expiring_within_days: Optional[int] = Query(default=None, ge=0, le=365),
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    scoped_branch: Optional[UUID] = Depends(get_branch_scope),
    context: AuthenticatedContext = Depends(require_roles(_DRIVER_LIST_ROLES)),
    db: Session = Depends(get_db),
) -> DriverListResponse:
    effective_request = branch_id if branch_id is not None else scoped_branch
    return DriverService(db).list_drivers(
        context=context,
        requested_branch_id=effective_request,
        status_filter=driver_status,
        is_active=is_active,
        expiring_within_days=expiring_within_days,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/{driver_id}", response_model=DriverResponse, status_code=status.HTTP_200_OK)
def get_driver(
    driver_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_DRIVER_DETAIL_ROLES)),
    db: Session = Depends(get_db),
) -> DriverResponse:
    return DriverService(db).get_driver(driver_id, context)


@router.patch("/{driver_id}", response_model=DriverResponse, status_code=status.HTTP_200_OK)
def update_driver(
    driver_id: UUID,
    payload: DriverUpdate,
    context: AuthenticatedContext = Depends(require_roles(_DRIVER_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> DriverResponse:
    return DriverService(db).update_driver(driver_id, payload, context)


@router.delete("/{driver_id}", response_model=DriverResponse, status_code=status.HTTP_200_OK)
def deactivate_driver(
    driver_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_DRIVER_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> DriverResponse:
    """Safely deactivate a driver and release any active vehicle assignment."""
    return DriverService(db).deactivate_driver(driver_id, context)
