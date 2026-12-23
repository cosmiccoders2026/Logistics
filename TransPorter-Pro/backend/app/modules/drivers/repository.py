"""SQLAlchemy repository for branch-scoped driver profiles."""

from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.enums import DriverStatus
from app.database.connection import lock_for_update_if_supported
from app.models.fleet import Driver, Vehicle, VehicleAssignment
from app.models.identity import Branch, User


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class DriverRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, driver_id: UUID, for_update: bool = False) -> Optional[Driver]:
        stmt = select(Driver).where(Driver.id == driver_id)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_employee_code(self, employee_code: str) -> Optional[Driver]:
        return self.db.execute(
            select(Driver).where(Driver.employee_code == employee_code.strip().upper())
        ).scalar_one_or_none()

    def get_by_license_number(self, license_number: str) -> Optional[Driver]:
        return self.db.execute(
            select(Driver).where(Driver.license_number == license_number.strip().upper())
        ).scalar_one_or_none()

    def get_by_user_id(self, user_id: UUID) -> Optional[Driver]:
        return self.db.execute(select(Driver).where(Driver.user_id == user_id)).scalar_one_or_none()

    def get_user_with_role(self, user_id: UUID) -> Optional[User]:
        return self.db.execute(
            select(User).options(joinedload(User.role)).where(User.id == user_id)
        ).scalar_one_or_none()

    def get_branch_by_id(self, branch_id: UUID) -> Optional[Branch]:
        return self.db.execute(select(Branch).where(Branch.id == branch_id)).scalar_one_or_none()

    def get_branch_names(self, branch_ids: List[UUID]) -> Dict[UUID, str]:
        if not branch_ids:
            return {}
        rows = self.db.execute(
            select(Branch.id, Branch.name).where(Branch.id.in_(set(branch_ids)))
        ).all()
        return {row[0]: row[1] for row in rows}

    def get_active_assignment_for_driver(self, driver_id: UUID) -> Optional[VehicleAssignment]:
        return self.db.execute(
            select(VehicleAssignment).where(
                VehicleAssignment.driver_id == driver_id,
                VehicleAssignment.released_at.is_(None),
            )
        ).scalar_one_or_none()

    def get_vehicle_by_id(self, vehicle_id: UUID, for_update: bool = False) -> Optional[Vehicle]:
        stmt = select(Vehicle).where(Vehicle.id == vehicle_id)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_active_assignments_map(
        self, driver_ids: List[UUID]
    ) -> Dict[UUID, Tuple[VehicleAssignment, Vehicle]]:
        if not driver_ids:
            return {}
        rows = self.db.execute(
            select(VehicleAssignment, Vehicle)
            .join(Vehicle, Vehicle.id == VehicleAssignment.vehicle_id)
            .where(
                VehicleAssignment.driver_id.in_(set(driver_ids)),
                VehicleAssignment.released_at.is_(None),
            )
        ).all()
        return {assignment.driver_id: (assignment, vehicle) for assignment, vehicle in rows}

    def list_drivers(
        self,
        branch_id: Optional[UUID] = None,
        status: Optional[DriverStatus] = None,
        is_active: Optional[bool] = None,
        expiring_within_days: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[Driver], int]:
        stmt = select(Driver)
        count_stmt = select(func.count(Driver.id))

        filters = []
        if branch_id is not None:
            filters.append(Driver.branch_id == branch_id)
        if status is not None:
            filters.append(Driver.status == status)
        if is_active is not None:
            filters.append(Driver.is_active.is_(is_active))
        if expiring_within_days is not None:
            cutoff = date.today() + timedelta(days=expiring_within_days)
            filters.append(Driver.license_expiry_date <= cutoff)
        if search is not None and search.strip():
            pattern = f"%{_escape_like(search.strip())}%"
            filters.append(
                or_(
                    Driver.employee_code.ilike(pattern, escape="\\"),
                    Driver.full_name.ilike(pattern, escape="\\"),
                    Driver.license_number.ilike(pattern, escape="\\"),
                )
            )

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.execute(count_stmt).scalar_one())
        offset = (page - 1) * page_size
        items = list(
            self.db.execute(
                stmt.order_by(Driver.full_name.asc()).offset(offset).limit(page_size)
            ).scalars().all()
        )
        return items, total

    def create(self, driver: Driver) -> Driver:
        self.db.add(driver)
        self.db.flush()
        return driver
