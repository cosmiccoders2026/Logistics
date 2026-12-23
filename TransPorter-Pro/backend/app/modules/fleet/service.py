"""Business logic for fleet vehicles, maintenance history, and driver assignments."""

from datetime import date, datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.authorization import record_security_audit_event
from app.core.dependencies import AuthenticatedContext, resolve_authorized_branch_id
from app.core.enums import DriverStatus, VehicleStatus
from app.models.fleet import Driver, Vehicle, VehicleAssignment, VehicleMaintenanceLog
from app.modules.fleet.repository import FleetRepository
from app.modules.fleet.schemas import (
    ActiveAssignmentSummary,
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


def _enum_val(raw, enum_cls):
    return raw if isinstance(raw, enum_cls) else enum_cls(raw)


def _to_vehicle_response(
    vehicle: Vehicle,
    branch_name: Optional[str] = None,
    active_pair: Optional[tuple[VehicleAssignment, Driver]] = None,
) -> VehicleResponse:
    summary = None
    if active_pair is not None:
        assignment, driver = active_pair
        summary = ActiveAssignmentSummary(
            assignment_id=assignment.id,
            driver_id=driver.id,
            driver_name=driver.full_name,
            driver_employee_code=driver.employee_code,
            assigned_at=assignment.assigned_at,
        )
    return VehicleResponse(
        id=vehicle.id,
        branch_id=vehicle.branch_id,
        branch_name=branch_name,
        registration_number=vehicle.registration_number,
        model=vehicle.model,
        body_type=vehicle.body_type,
        max_weight_kg=vehicle.max_weight_kg,
        max_volume_cbm=vehicle.max_volume_cbm,
        status=_enum_val(vehicle.status, VehicleStatus),
        last_service_date=vehicle.last_service_date,
        is_active=vehicle.is_active,
        active_assignment=summary,
        created_at=vehicle.created_at,
        updated_at=vehicle.updated_at,
    )


def _to_maintenance_response(log: VehicleMaintenanceLog) -> MaintenanceLogResponse:
    return MaintenanceLogResponse(
        id=log.id,
        branch_id=log.branch_id,
        vehicle_id=log.vehicle_id,
        service_date=log.service_date,
        description=log.description,
        cost_amount=log.cost_amount,
        odometer_km=log.odometer_km,
        next_service_due=log.next_service_due,
        created_at=log.created_at,
    )


def _to_assignment_response(
    assignment: VehicleAssignment,
    vehicle_registration: Optional[str] = None,
    driver: Optional[Driver] = None,
) -> VehicleAssignmentResponse:
    return VehicleAssignmentResponse(
        id=assignment.id,
        branch_id=assignment.branch_id,
        vehicle_id=assignment.vehicle_id,
        vehicle_registration=vehicle_registration,
        driver_id=assignment.driver_id,
        driver_name=driver.full_name if driver else None,
        driver_employee_code=driver.employee_code if driver else None,
        assigned_at=assignment.assigned_at,
        released_at=assignment.released_at,
        notes=assignment.notes,
        created_at=assignment.created_at,
    )


class FleetService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = FleetRepository(db)

    def _get_authorized_vehicle(
        self, vehicle_id: UUID, context: AuthenticatedContext, for_update: bool = False
    ) -> Vehicle:
        vehicle = self.repo.get_vehicle_by_id(vehicle_id, for_update=for_update)
        if vehicle is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")
        resolve_authorized_branch_id(context, vehicle.branch_id)
        return vehicle

    def _release_open_assignment(
        self, vehicle: Vehicle, notes: Optional[str] = None
    ) -> Optional[VehicleAssignment]:
        active = self.repo.get_active_assignment_for_vehicle(vehicle.id)
        if active is None:
            return None
        active.released_at = datetime.now(timezone.utc)
        if notes:
            active.notes = f"{active.notes}\n{notes.strip()}" if active.notes else notes.strip()
        driver = self.repo.get_driver_by_id(active.driver_id, for_update=True)
        if driver is not None and _enum_val(driver.status, DriverStatus) == DriverStatus.ASSIGNED:
            driver.status = DriverStatus.AVAILABLE
        if _enum_val(vehicle.status, VehicleStatus) == VehicleStatus.ASSIGNED:
            vehicle.status = VehicleStatus.AVAILABLE
        return active

    def create_vehicle(self, payload: VehicleCreate, context: AuthenticatedContext) -> VehicleResponse:
        target_branch_id = resolve_authorized_branch_id(context, payload.branch_id)
        if target_branch_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="branch_id is required when registering a vehicle.",
            )
        branch = self.repo.get_branch_by_id(target_branch_id)
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")

        reg_number = payload.registration_number.strip().upper()
        if self.repo.get_vehicle_by_registration(reg_number) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A vehicle with this registration number already exists.",
            )

        vehicle = Vehicle(
            branch_id=target_branch_id,
            registration_number=reg_number,
            model=payload.model.strip(),
            body_type=payload.body_type.strip(),
            max_weight_kg=payload.max_weight_kg,
            max_volume_cbm=payload.max_volume_cbm,
            status=VehicleStatus.AVAILABLE,
            last_service_date=payload.last_service_date,
            is_active=True,
        )
        self.repo.create_vehicle(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return _to_vehicle_response(vehicle, branch_name=branch.name)

    def list_vehicles(
        self,
        context: AuthenticatedContext,
        requested_branch_id: Optional[UUID] = None,
        status_filter: Optional[VehicleStatus] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> VehicleListResponse:
        effective_branch = resolve_authorized_branch_id(context, requested_branch_id)
        items, total = self.repo.list_vehicles(
            branch_id=effective_branch,
            status=status_filter,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        branch_names = self.repo.get_branch_names([v.branch_id for v in items])
        assignments = self.repo.get_active_assignments_map([v.id for v in items])
        return VehicleListResponse(
            items=[
                _to_vehicle_response(v, branch_names.get(v.branch_id), assignments.get(v.id))
                for v in items
            ],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_vehicle(self, vehicle_id: UUID, context: AuthenticatedContext) -> VehicleResponse:
        vehicle = self._get_authorized_vehicle(vehicle_id, context)
        branch_names = self.repo.get_branch_names([vehicle.branch_id])
        assignments = self.repo.get_active_assignments_map([vehicle.id])
        return _to_vehicle_response(vehicle, branch_names.get(vehicle.branch_id), assignments.get(vehicle.id))

    def update_vehicle(
        self,
        vehicle_id: UUID,
        payload: VehicleUpdate,
        context: AuthenticatedContext,
    ) -> VehicleResponse:
        vehicle = self._get_authorized_vehicle(vehicle_id, context, for_update=True)
        current_status = _enum_val(vehicle.status, VehicleStatus)

        if payload.branch_id is not None and payload.branch_id != vehicle.branch_id:
            if not context.is_super_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot transfer vehicles outside your authorized branch.",
                )
            if self.repo.get_active_assignment_for_vehicle(vehicle.id) is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Release the active driver assignment before transferring this vehicle.",
                )
            if current_status == VehicleStatus.ON_TRIP:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot transfer a vehicle currently on a trip.",
                )
            if self.repo.get_branch_by_id(payload.branch_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
            prev_branch = vehicle.branch_id
            vehicle.branch_id = payload.branch_id
            record_security_audit_event(
                self.db,
                event_type="VEHICLE_BRANCH_TRANSFERRED",
                outcome="SUCCESS",
                actor_user_id=context.user_id,
                reason=f"vehicle={vehicle.id};from={prev_branch};to={payload.branch_id}",
            )

        if payload.is_active is False or payload.status == VehicleStatus.INACTIVE:
            if current_status == VehicleStatus.ON_TRIP:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot deactivate a vehicle while it is on a trip.",
                )
            self._release_open_assignment(vehicle, notes="Auto-released on vehicle deactivation.")
            vehicle.is_active = False
            vehicle.status = VehicleStatus.INACTIVE
        elif payload.status is not None:
            if current_status == VehicleStatus.ON_TRIP and payload.status in {
                VehicleStatus.MAINTENANCE,
                VehicleStatus.AVAILABLE,
            }:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot change an ON_TRIP vehicle directly to MAINTENANCE or AVAILABLE.",
                )
            vehicle.status = payload.status
            if payload.is_active is not None:
                vehicle.is_active = payload.is_active
        elif payload.is_active is True:
            vehicle.is_active = True
            if current_status == VehicleStatus.INACTIVE:
                vehicle.status = VehicleStatus.AVAILABLE

        if payload.model is not None:
            vehicle.model = payload.model.strip()
        if payload.body_type is not None:
            vehicle.body_type = payload.body_type.strip()
        if payload.max_weight_kg is not None:
            vehicle.max_weight_kg = payload.max_weight_kg
        if payload.max_volume_cbm is not None:
            vehicle.max_volume_cbm = payload.max_volume_cbm
        if payload.last_service_date is not None:
            vehicle.last_service_date = payload.last_service_date

        self.db.commit()
        self.db.refresh(vehicle)
        branch_names = self.repo.get_branch_names([vehicle.branch_id])
        assignments = self.repo.get_active_assignments_map([vehicle.id])
        return _to_vehicle_response(vehicle, branch_names.get(vehicle.branch_id), assignments.get(vehicle.id))

    def deactivate_vehicle(self, vehicle_id: UUID, context: AuthenticatedContext) -> VehicleResponse:
        return self.update_vehicle(
            vehicle_id,
            VehicleUpdate(status=VehicleStatus.INACTIVE, is_active=False),
            context,
        )

    def add_maintenance_log(
        self,
        vehicle_id: UUID,
        payload: MaintenanceLogCreate,
        context: AuthenticatedContext,
    ) -> MaintenanceLogResponse:
        vehicle = self._get_authorized_vehicle(vehicle_id, context, for_update=True)
        current_status = _enum_val(vehicle.status, VehicleStatus)

        if payload.next_service_due is not None and payload.next_service_due < payload.service_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="next_service_due cannot be earlier than service_date.",
            )

        if payload.mark_in_maintenance:
            if current_status == VehicleStatus.ON_TRIP:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot place an ON_TRIP vehicle into maintenance.",
                )
            vehicle.status = VehicleStatus.MAINTENANCE

        if vehicle.last_service_date is None or payload.service_date >= vehicle.last_service_date:
            vehicle.last_service_date = payload.service_date

        log = VehicleMaintenanceLog(
            branch_id=vehicle.branch_id,
            vehicle_id=vehicle.id,
            service_date=payload.service_date,
            description=payload.description.strip(),
            cost_amount=payload.cost_amount,
            odometer_km=payload.odometer_km,
            next_service_due=payload.next_service_due,
        )
        self.repo.create_maintenance_log(log)
        self.db.commit()
        self.db.refresh(log)
        return _to_maintenance_response(log)

    def list_maintenance_logs(
        self,
        vehicle_id: UUID,
        context: AuthenticatedContext,
    ) -> MaintenanceLogListResponse:
        self._get_authorized_vehicle(vehicle_id, context)
        logs = self.repo.list_maintenance_logs(vehicle_id)
        return MaintenanceLogListResponse(
            items=[_to_maintenance_response(entry) for entry in logs],
            total=len(logs),
        )

    def assign_driver(
        self,
        vehicle_id: UUID,
        payload: VehicleAssignmentCreate,
        context: AuthenticatedContext,
    ) -> VehicleAssignmentResponse:
        vehicle = self._get_authorized_vehicle(vehicle_id, context, for_update=True)
        driver = self.repo.get_driver_by_id(payload.driver_id, for_update=True)
        if driver is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")

        if not context.is_super_admin and driver.branch_id != context.branch_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for the requested driver.",
            )
        if driver.branch_id != vehicle.branch_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle and driver must belong to the same branch.",
            )

        vehicle_status = _enum_val(vehicle.status, VehicleStatus)
        driver_status = _enum_val(driver.status, DriverStatus)

        if not vehicle.is_active or vehicle_status != VehicleStatus.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vehicle is not available for assignment (current status: {vehicle_status.value}).",
            )
        if not driver.is_active or driver_status != DriverStatus.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Driver is not available for assignment (current status: {driver_status.value}).",
            )
        if driver.license_expiry_date < date.today():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot assign a driver with an expired license.",
            )
        if self.repo.get_active_assignment_for_vehicle(vehicle.id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Vehicle already has an active driver assignment.",
            )
        if self.repo.get_active_assignment_for_driver(driver.id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Driver is already assigned to another vehicle.",
            )

        assignment = VehicleAssignment(
            branch_id=vehicle.branch_id,
            vehicle_id=vehicle.id,
            driver_id=driver.id,
            assigned_at=datetime.now(timezone.utc),
            notes=payload.notes.strip() if payload.notes else None,
        )
        vehicle.status = VehicleStatus.ASSIGNED
        driver.status = DriverStatus.ASSIGNED
        self.repo.create_assignment(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        return _to_assignment_response(
            assignment,
            vehicle_registration=vehicle.registration_number,
            driver=driver,
        )

    def list_assignments(
        self,
        vehicle_id: UUID,
        context: AuthenticatedContext,
    ) -> VehicleAssignmentListResponse:
        vehicle = self._get_authorized_vehicle(vehicle_id, context)
        rows = self.repo.list_assignments_for_vehicle(vehicle.id)
        return VehicleAssignmentListResponse(
            items=[
                _to_assignment_response(a, vehicle_registration=vehicle.registration_number, driver=d)
                for a, d in rows
            ],
            total=len(rows),
        )

    def release_assignment(
        self,
        vehicle_id: UUID,
        assignment_id: UUID,
        payload: VehicleAssignmentRelease,
        context: AuthenticatedContext,
    ) -> VehicleAssignmentResponse:
        vehicle = self._get_authorized_vehicle(vehicle_id, context, for_update=True)
        assignment = self.repo.get_assignment_by_id(assignment_id, vehicle.id)
        if assignment is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
        if assignment.released_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Assignment has already been released.",
            )
        if _enum_val(vehicle.status, VehicleStatus) == VehicleStatus.ON_TRIP:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot release assignment while vehicle is on a trip.",
            )

        assignment.released_at = datetime.now(timezone.utc)
        if payload.notes:
            cleaned = payload.notes.strip()
            assignment.notes = f"{assignment.notes}\n{cleaned}" if assignment.notes else cleaned

        driver = self.repo.get_driver_by_id(assignment.driver_id, for_update=True)
        if driver is not None and _enum_val(driver.status, DriverStatus) == DriverStatus.ASSIGNED:
            driver.status = DriverStatus.AVAILABLE
        if _enum_val(vehicle.status, VehicleStatus) == VehicleStatus.ASSIGNED:
            vehicle.status = VehicleStatus.AVAILABLE

        self.db.commit()
        self.db.refresh(assignment)
        return _to_assignment_response(
            assignment,
            vehicle_registration=vehicle.registration_number,
            driver=driver,
        )
