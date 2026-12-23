"""Business logic for driver profiles, license compliance, and branch isolation."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.authorization import assert_driver_object_access, record_security_audit_event
from app.core.dependencies import AuthenticatedContext, resolve_authorized_branch_id
from app.core.enums import DriverStatus, RoleName, VehicleStatus
from app.models.fleet import Driver, Vehicle, VehicleAssignment
from app.modules.drivers.repository import DriverRepository
from app.modules.drivers.schemas import (
    ActiveVehicleSummary,
    DriverCreate,
    DriverListResponse,
    DriverResponse,
    DriverUpdate,
)

_LICENSE_WARNING_DAYS = 30


def _enum_val(raw, enum_cls):
    return raw if isinstance(raw, enum_cls) else enum_cls(raw)


def _to_response(
    driver: Driver,
    branch_name: Optional[str] = None,
    active_pair: Optional[tuple[VehicleAssignment, Vehicle]] = None,
) -> DriverResponse:
    today = date.today()
    expired = driver.license_expiry_date < today
    expiring_soon = (not expired) and (driver.license_expiry_date <= today + timedelta(days=_LICENSE_WARNING_DAYS))

    summary = None
    if active_pair is not None:
        assignment, vehicle = active_pair
        summary = ActiveVehicleSummary(
            assignment_id=assignment.id,
            vehicle_id=vehicle.id,
            vehicle_registration=vehicle.registration_number,
            vehicle_model=vehicle.model,
            assigned_at=assignment.assigned_at,
        )

    return DriverResponse(
        id=driver.id,
        branch_id=driver.branch_id,
        branch_name=branch_name,
        user_id=driver.user_id,
        employee_code=driver.employee_code,
        full_name=driver.full_name,
        phone=driver.phone,
        license_number=driver.license_number,
        license_expiry_date=driver.license_expiry_date,
        license_expired=expired,
        license_expiring_soon=expiring_soon,
        status=_enum_val(driver.status, DriverStatus),
        is_active=driver.is_active,
        active_assignment=summary,
        created_at=driver.created_at,
        updated_at=driver.updated_at,
    )


class DriverService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = DriverRepository(db)

    def _validate_user_link(
        self,
        user_id: UUID,
        target_branch_id: UUID,
        existing_driver_id: Optional[UUID] = None,
    ) -> None:
        user = self.repo.get_user_with_role(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked user not found.")
        role_val = _enum_val(user.role.name, RoleName)
        if role_val != RoleName.DRIVER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Linked user account must have the DRIVER role.",
            )
        if user.branch_id != target_branch_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Linked user account must belong to the same branch as the driver.",
            )
        other_driver = self.repo.get_by_user_id(user_id)
        if other_driver is not None and other_driver.id != existing_driver_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This user account is already linked to another driver profile.",
            )

    def create_driver(self, payload: DriverCreate, context: AuthenticatedContext) -> DriverResponse:
        target_branch_id = resolve_authorized_branch_id(context, payload.branch_id)
        if target_branch_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="branch_id is required when onboarding a driver.",
            )
        branch = self.repo.get_branch_by_id(target_branch_id)
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")

        if payload.license_expiry_date < date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot onboard a driver with an expired license.",
            )

        emp_code = payload.employee_code.strip().upper()
        if self.repo.get_by_employee_code(emp_code) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A driver with this employee code already exists.",
            )

        lic_number = payload.license_number.strip().upper()
        if self.repo.get_by_license_number(lic_number) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A driver with this license number already exists.",
            )

        if payload.user_id is not None:
            self._validate_user_link(payload.user_id, target_branch_id)

        driver = Driver(
            branch_id=target_branch_id,
            user_id=payload.user_id,
            employee_code=emp_code,
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip(),
            license_number=lic_number,
            license_expiry_date=payload.license_expiry_date,
            status=DriverStatus.AVAILABLE,
            is_active=True,
        )
        self.repo.create(driver)
        self.db.commit()
        self.db.refresh(driver)
        return _to_response(driver, branch_name=branch.name)

    def list_drivers(
        self,
        context: AuthenticatedContext,
        requested_branch_id: Optional[UUID] = None,
        status_filter: Optional[DriverStatus] = None,
        is_active: Optional[bool] = None,
        expiring_within_days: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> DriverListResponse:
        effective_branch = resolve_authorized_branch_id(context, requested_branch_id)
        items, total = self.repo.list_drivers(
            branch_id=effective_branch,
            status=status_filter,
            is_active=is_active,
            expiring_within_days=expiring_within_days,
            search=search,
            page=page,
            page_size=page_size,
        )
        branch_names = self.repo.get_branch_names([d.branch_id for d in items])
        assignments = self.repo.get_active_assignments_map([d.id for d in items])
        return DriverListResponse(
            items=[
                _to_response(d, branch_names.get(d.branch_id), assignments.get(d.id))
                for d in items
            ],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_driver(self, driver_id: UUID, context: AuthenticatedContext) -> DriverResponse:
        driver = self.repo.get_by_id(driver_id)
        if driver is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")

        assert_driver_object_access(context, driver.user_id, driver.branch_id)

        branch_names = self.repo.get_branch_names([driver.branch_id])
        assignments = self.repo.get_active_assignments_map([driver.id])
        return _to_response(driver, branch_names.get(driver.branch_id), assignments.get(driver.id))

    def update_driver(
        self,
        driver_id: UUID,
        payload: DriverUpdate,
        context: AuthenticatedContext,
    ) -> DriverResponse:
        driver = self.repo.get_by_id(driver_id, for_update=True)
        if driver is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")
        resolve_authorized_branch_id(context, driver.branch_id)

        current_status = _enum_val(driver.status, DriverStatus)
        target_branch_id = driver.branch_id

        if payload.branch_id is not None and payload.branch_id != driver.branch_id:
            if not context.is_super_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot transfer drivers outside your authorized branch.",
                )
            if self.repo.get_active_assignment_for_driver(driver.id) is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Release the active vehicle assignment before transferring this driver.",
                )
            if current_status == DriverStatus.ON_TRIP:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot transfer a driver currently on a trip.",
                )
            if self.repo.get_branch_by_id(payload.branch_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
            prev_branch = driver.branch_id
            target_branch_id = payload.branch_id
            driver.branch_id = payload.branch_id
            record_security_audit_event(
                self.db,
                event_type="DRIVER_BRANCH_TRANSFERRED",
                outcome="SUCCESS",
                user_id=driver.user_id,
                actor_user_id=context.user_id,
                reason=f"driver={driver.id};from={prev_branch};to={payload.branch_id}",
            )

        if payload.license_number is not None:
            new_lic = payload.license_number.strip().upper()
            existing = self.repo.get_by_license_number(new_lic)
            if existing is not None and existing.id != driver.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A driver with this license number already exists.",
                )
            driver.license_number = new_lic

        if payload.user_id is not None:
            self._validate_user_link(payload.user_id, target_branch_id, existing_driver_id=driver.id)
            driver.user_id = payload.user_id

        if payload.is_active is False or payload.status == DriverStatus.INACTIVE:
            if current_status == DriverStatus.ON_TRIP:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot deactivate a driver while on a trip.",
                )
            active_assignment = self.repo.get_active_assignment_for_driver(driver.id)
            if active_assignment is not None:
                active_assignment.released_at = datetime.now(timezone.utc)
                note = "Auto-released on driver deactivation."
                active_assignment.notes = (
                    f"{active_assignment.notes}\n{note}" if active_assignment.notes else note
                )
                vehicle = self.repo.get_vehicle_by_id(active_assignment.vehicle_id, for_update=True)
                if vehicle is not None and _enum_val(vehicle.status, VehicleStatus) == VehicleStatus.ASSIGNED:
                    vehicle.status = VehicleStatus.AVAILABLE
            driver.is_active = False
            driver.status = DriverStatus.INACTIVE
        elif payload.status is not None:
            if current_status == DriverStatus.ON_TRIP and payload.status in {
                DriverStatus.OFF_DUTY,
                DriverStatus.AVAILABLE,
            }:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot change an ON_TRIP driver directly to OFF_DUTY or AVAILABLE.",
                )
            driver.status = payload.status
            if payload.is_active is not None:
                driver.is_active = payload.is_active
        elif payload.is_active is True:
            driver.is_active = True
            if current_status == DriverStatus.INACTIVE:
                driver.status = DriverStatus.AVAILABLE

        if payload.full_name is not None:
            driver.full_name = payload.full_name.strip()
        if payload.phone is not None:
            driver.phone = payload.phone.strip()
        if payload.license_expiry_date is not None:
            driver.license_expiry_date = payload.license_expiry_date

        self.db.commit()
        self.db.refresh(driver)
        branch_names = self.repo.get_branch_names([driver.branch_id])
        assignments = self.repo.get_active_assignments_map([driver.id])
        return _to_response(driver, branch_names.get(driver.branch_id), assignments.get(driver.id))

    def deactivate_driver(self, driver_id: UUID, context: AuthenticatedContext) -> DriverResponse:
        return self.update_driver(
            driver_id,
            DriverUpdate(status=DriverStatus.INACTIVE, is_active=False),
            context,
        )
