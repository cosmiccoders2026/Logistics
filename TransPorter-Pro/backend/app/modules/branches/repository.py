"""SQLAlchemy repository for branches and real-time aggregate branch metrics."""

from decimal import Decimal
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import DriverStatus, ShipmentStatus, TripStatus, VehicleStatus
from app.models.finance import Expense, Invoice
from app.models.fleet import Driver, Vehicle
from app.models.identity import Branch
from app.models.shipments import Shipment
from app.models.trips import Trip


class BranchRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, branch_id: UUID) -> Optional[Branch]:
        return self.db.execute(select(Branch).where(Branch.id == branch_id)).scalar_one_or_none()

    def get_by_code_or_name(self, code: str, name: str) -> Optional[Branch]:
        stmt = select(Branch).where((Branch.code == code.upper()) | (Branch.name == name))
        return self.db.execute(stmt).scalar_one_or_none()

    def list_branches(self, scoped_branch_id: Optional[UUID] = None) -> List[Branch]:
        stmt = select(Branch)
        if scoped_branch_id is not None:
            stmt = stmt.where(Branch.id == scoped_branch_id)
        return list(self.db.execute(stmt.order_by(Branch.name.asc())).scalars().all())

    def create(self, branch: Branch) -> Branch:
        self.db.add(branch)
        self.db.flush()
        return branch

    def get_performance_aggregates(self, branch_id: UUID) -> Dict[str, object]:
        total_vehicles = int(
            self.db.execute(
                select(func.count(Vehicle.id)).where(Vehicle.branch_id == branch_id, Vehicle.is_active.is_(True))
            ).scalar_one()
        )
        available_vehicles = int(
            self.db.execute(
                select(func.count(Vehicle.id)).where(
                    Vehicle.branch_id == branch_id,
                    Vehicle.is_active.is_(True),
                    Vehicle.status == VehicleStatus.AVAILABLE,
                )
            ).scalar_one()
        )
        active_drivers = int(
            self.db.execute(
                select(func.count(Driver.id)).where(
                    Driver.branch_id == branch_id,
                    Driver.is_active.is_(True),
                    Driver.status != DriverStatus.INACTIVE,
                )
            ).scalar_one()
        )
        total_shipments = int(
            self.db.execute(
                select(func.count(Shipment.id)).where(Shipment.branch_id == branch_id)
            ).scalar_one()
        )
        delivered_shipments = int(
            self.db.execute(
                select(func.count(Shipment.id)).where(
                    Shipment.branch_id == branch_id,
                    Shipment.status == ShipmentStatus.DELIVERED,
                )
            ).scalar_one()
        )
        delayed_shipments = int(
            self.db.execute(
                select(func.count(Shipment.id)).where(
                    Shipment.branch_id == branch_id,
                    Shipment.status == ShipmentStatus.DELAYED,
                )
            ).scalar_one()
        )
        active_trip_statuses = [TripStatus.DISPATCHED, TripStatus.IN_TRANSIT, TripStatus.DELAYED]
        active_trips = int(
            self.db.execute(
                select(func.count(Trip.id)).where(
                    Trip.branch_id == branch_id,
                    Trip.status.in_(active_trip_statuses),
                )
            ).scalar_one()
        )
        revenue = self.db.execute(
            select(func.coalesce(func.sum(Invoice.total_amount), Decimal("0.00"))).where(
                Invoice.branch_id == branch_id
            )
        ).scalar_one()
        expenses = self.db.execute(
            select(func.coalesce(func.sum(Expense.amount), Decimal("0.00"))).where(
                Expense.branch_id == branch_id
            )
        ).scalar_one()

        max_w = Decimal(
            self.db.execute(
                select(func.coalesce(func.sum(Vehicle.max_weight_kg), Decimal("0.000"))).where(
                    Vehicle.branch_id == branch_id, Vehicle.is_active.is_(True)
                )
            ).scalar_one()
        )
        max_v = Decimal(
            self.db.execute(
                select(func.coalesce(func.sum(Vehicle.max_volume_cbm), Decimal("0.000"))).where(
                    Vehicle.branch_id == branch_id, Vehicle.is_active.is_(True)
                )
            ).scalar_one()
        )
        loaded_w = Decimal(
            self.db.execute(
                select(func.coalesce(func.sum(Trip.loaded_weight_kg), Decimal("0.000"))).where(
                    Trip.branch_id == branch_id, Trip.status.in_(active_trip_statuses)
                )
            ).scalar_one()
        )
        loaded_v = Decimal(
            self.db.execute(
                select(func.coalesce(func.sum(Trip.loaded_volume_cbm), Decimal("0.000"))).where(
                    Trip.branch_id == branch_id, Trip.status.in_(active_trip_statuses)
                )
            ).scalar_one()
        )

        w_pct = float(round((loaded_w / max_w) * 100, 1)) if max_w > 0 else 0.0
        v_pct = float(round((loaded_v / max_v) * 100, 1)) if max_v > 0 else 0.0

        return {
            "total_vehicles": total_vehicles,
            "available_vehicles": available_vehicles,
            "active_drivers": active_drivers,
            "total_shipments": total_shipments,
            "delivered_shipments": delivered_shipments,
            "delayed_shipments": delayed_shipments,
            "active_trips": active_trips,
            "total_invoiced_revenue": Decimal(revenue),
            "total_expenses": Decimal(expenses),
            "weight_capacity_utilization_pct": min(100.0, w_pct),
            "volume_capacity_utilization_pct": min(100.0, v_pct),
        }
