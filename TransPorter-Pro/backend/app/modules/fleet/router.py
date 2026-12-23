"""API v1 routes for fleet management, maintenance logs, and driver assignments."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedContext, get_branch_scope, get_db, require_roles
from app.core.enums import RoleName, VehicleStatus
from app.modules.fleet.schemas import (
    MaintenanceLogCreate,
    MaintenanceLogListResponse,
    MaintenanceLogResponse,
    VehicleAssignmentCreate,
    VehicleAssignmentListResponse,
    VehicleAssignmentRelease,
    VehicleAssignmentResponse,
    VehicleCreate,
    VehicleListResponse,
    VehicleResponse,
    VehicleUpdate,
)
from app.modules.fleet.service import FleetService

router = APIRouter(prefix="/fleet", tags=["Fleet"])

_FLEET_READ_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER, RoleName.OPERATIONS_EMPLOYEE]
_FLEET_WRITE_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER]
_FLEET_OPS_ROLES = [RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER, RoleName.OPERATIONS_EMPLOYEE]


@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleResponse:
    return FleetService(db).create_vehicle(payload, context)


@router.get("", response_model=VehicleListResponse, status_code=status.HTTP_200_OK)
def list_vehicles(
    branch_id: Optional[UUID] = Query(default=None),
    vehicle_status: Optional[VehicleStatus] = Query(default=None, alias="status"),
    is_active: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    scoped_branch: Optional[UUID] = Depends(get_branch_scope),
    context: AuthenticatedContext = Depends(require_roles(_FLEET_READ_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleListResponse:
    effective_request = branch_id if branch_id is not None else scoped_branch
    return FleetService(db).list_vehicles(
        context=context,
        requested_branch_id=effective_request,
        status_filter=vehicle_status,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/{vehicle_id}", response_model=VehicleResponse, status_code=status.HTTP_200_OK)
def get_vehicle(
    vehicle_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_READ_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleResponse:
    return FleetService(db).get_vehicle(vehicle_id, context)


@router.patch("/{vehicle_id}", response_model=VehicleResponse, status_code=status.HTTP_200_OK)
def update_vehicle(
    vehicle_id: UUID,
    payload: VehicleUpdate,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleResponse:
    return FleetService(db).update_vehicle(vehicle_id, payload, context)


@router.delete("/{vehicle_id}", response_model=VehicleResponse, status_code=status.HTTP_200_OK)
def deactivate_vehicle(
    vehicle_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleResponse:
    """Safely deactivate a vehicle and release any active driver assignment."""
    return FleetService(db).deactivate_vehicle(vehicle_id, context)


@router.post(
    "/{vehicle_id}/maintenance",
    response_model=MaintenanceLogResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_maintenance_log(
    vehicle_id: UUID,
    payload: MaintenanceLogCreate,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_OPS_ROLES)),
    db: Session = Depends(get_db),
) -> MaintenanceLogResponse:
    return FleetService(db).add_maintenance_log(vehicle_id, payload, context)


@router.get(
    "/{vehicle_id}/maintenance",
    response_model=MaintenanceLogListResponse,
    status_code=status.HTTP_200_OK,
)
def list_maintenance_logs(
    vehicle_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_READ_ROLES)),
    db: Session = Depends(get_db),
) -> MaintenanceLogListResponse:
    return FleetService(db).list_maintenance_logs(vehicle_id, context)


@router.post(
    "/{vehicle_id}/assignments",
    response_model=VehicleAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_driver(
    vehicle_id: UUID,
    payload: VehicleAssignmentCreate,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_OPS_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleAssignmentResponse:
    return FleetService(db).assign_driver(vehicle_id, payload, context)


@router.get(
    "/{vehicle_id}/assignments",
    response_model=VehicleAssignmentListResponse,
    status_code=status.HTTP_200_OK,
)
def list_assignments(
    vehicle_id: UUID,
    context: AuthenticatedContext = Depends(require_roles(_FLEET_READ_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleAssignmentListResponse:
    return FleetService(db).list_assignments(vehicle_id, context)


@router.post(
    "/{vehicle_id}/assignments/{assignment_id}/release",
    response_model=VehicleAssignmentResponse,
    status_code=status.HTTP_200_OK,
)
def release_assignment(
    vehicle_id: UUID,
    assignment_id: UUID,
    payload: Optional[VehicleAssignmentRelease] = Body(default=None),
    context: AuthenticatedContext = Depends(require_roles(_FLEET_OPS_ROLES)),
    db: Session = Depends(get_db),
) -> VehicleAssignmentResponse:
    return FleetService(db).release_assignment(
        vehicle_id,
        assignment_id,
        payload or VehicleAssignmentRelease(),
        context,
    )
