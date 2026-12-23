"""SQLAlchemy repository for fleet vehicles, maintenance logs, and assignments."""

from typing import Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import VehicleStatus
from app.database.connection import lock_for_update_if_supported
from app.models.fleet import Driver, Vehicle, VehicleAssignment, VehicleMaintenanceLog
from app.models.identity import Branch


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class FleetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_vehicle_by_id(self, vehicle_id: UUID, for_update: bool = False) -> Optional[Vehicle]:
        stmt = select(Vehicle).where(Vehicle.id == vehicle_id)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_vehicle_by_registration(self, registration_number: str) -> Optional[Vehicle]:
        normalized = registration_number.strip().upper()
        return self.db.execute(
            select(Vehicle).where(Vehicle.registration_number == normalized)
        ).scalar_one_or_none()

    def get_driver_by_id(self, driver_id: UUID, for_update: bool = False) -> Optional[Driver]:
        stmt = select(Driver).where(Driver.id == driver_id)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_branch_by_id(self, branch_id: UUID) -> Optional[Branch]:
        return self.db.execute(select(Branch).where(Branch.id == branch_id)).scalar_one_or_none()

    def get_branch_names(self, branch_ids: List[UUID]) -> Dict[UUID, str]:
        if not branch_ids:
            return {}
        rows = self.db.execute(
            select(Branch.id, Branch.name).where(Branch.id.in_(set(branch_ids)))
        ).all()
        return {row[0]: row[1] for row in rows}

    def list_vehicles(
        self,
        branch_id: Optional[UUID] = None,
        status: Optional[VehicleStatus] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[Vehicle], int]:
        stmt = select(Vehicle)
        count_stmt = select(func.count(Vehicle.id))

        filters = []
        if branch_id is not None:
            filters.append(Vehicle.branch_id == branch_id)
        if status is not None:
            filters.append(Vehicle.status == status)
        if is_active is not None:
            filters.append(Vehicle.is_active.is_(is_active))
        if search is not None and search.strip():
            pattern = f"%{_escape_like(search.strip())}%"
            filters.append(
                or_(
                    Vehicle.registration_number.ilike(pattern, escape="\\"),
                    Vehicle.model.ilike(pattern, escape="\\"),
                    Vehicle.body_type.ilike(pattern, escape="\\"),
                )
            )

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.execute(count_stmt).scalar_one())
        offset = (page - 1) * page_size
        items = list(
            self.db.execute(
                stmt.order_by(Vehicle.registration_number.asc()).offset(offset).limit(page_size)
            ).scalars().all()
        )
        return items, total

    def create_vehicle(self, vehicle: Vehicle) -> Vehicle:
        self.db.add(vehicle)
        self.db.flush()
        return vehicle

    def create_maintenance_log(self, log: VehicleMaintenanceLog) -> VehicleMaintenanceLog:
        self.db.add(log)
        self.db.flush()
        return log

    def list_maintenance_logs(self, vehicle_id: UUID) -> List[VehicleMaintenanceLog]:
        stmt = (
            select(VehicleMaintenanceLog)
            .where(VehicleMaintenanceLog.vehicle_id == vehicle_id)
            .order_by(VehicleMaintenanceLog.service_date.desc(), VehicleMaintenanceLog.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_active_assignment_for_vehicle(self, vehicle_id: UUID) -> Optional[VehicleAssignment]:
        stmt = select(VehicleAssignment).where(
            VehicleAssignment.vehicle_id == vehicle_id,
            VehicleAssignment.released_at.is_(None),
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_active_assignment_for_driver(self, driver_id: UUID) -> Optional[VehicleAssignment]:
        stmt = select(VehicleAssignment).where(
            VehicleAssignment.driver_id == driver_id,
            VehicleAssignment.released_at.is_(None),
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_active_assignments_map(
        self, vehicle_ids: List[UUID]
    ) -> Dict[UUID, Tuple[VehicleAssignment, Driver]]:
        if not vehicle_ids:
            return {}
        rows = self.db.execute(
            select(VehicleAssignment, Driver)
            .join(Driver, Driver.id == VehicleAssignment.driver_id)
            .where(
                VehicleAssignment.vehicle_id.in_(set(vehicle_ids)),
                VehicleAssignment.released_at.is_(None),
            )
        ).all()
        return {assignment.vehicle_id: (assignment, driver) for assignment, driver in rows}

    def get_assignment_by_id(self, assignment_id: UUID, vehicle_id: UUID) -> Optional[VehicleAssignment]:
        stmt = select(VehicleAssignment).where(
            VehicleAssignment.id == assignment_id,
            VehicleAssignment.vehicle_id == vehicle_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_assignments_for_vehicle(
        self, vehicle_id: UUID
    ) -> List[Tuple[VehicleAssignment, Driver]]:
        rows = self.db.execute(
            select(VehicleAssignment, Driver)
            .join(Driver, Driver.id == VehicleAssignment.driver_id)
            .where(VehicleAssignment.vehicle_id == vehicle_id)
            .order_by(VehicleAssignment.assigned_at.desc())
        ).all()
        return [(assignment, driver) for assignment, driver in rows]

    def create_assignment(self, assignment: VehicleAssignment) -> VehicleAssignment:
        self.db.add(assignment)
        self.db.flush()
        return assignment
