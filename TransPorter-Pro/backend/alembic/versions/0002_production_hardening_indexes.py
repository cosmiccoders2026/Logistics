"""Production hardening indexes and domain check constraints.

Revision ID: 0002_production_hardening
Revises: 0001_initial_schema
Create Date: 2026-12-22 21:40:00
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0002_production_hardening"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_INDEXES = [
    ("ix_shipments_branch_created", "shipments", ["branch_id", "created_at"]),
    ("ix_shipments_status", "shipments", ["status"]),
    ("ix_shipment_events_actor_user_id", "shipment_events", ["actor_user_id"]),
    ("ix_trips_branch_created", "trips", ["branch_id", "created_at"]),
    ("ix_trips_status", "trips", ["status"]),
    ("ix_gps_telemetry_vehicle_recorded", "gps_telemetry", ["vehicle_id", "recorded_at"]),
    ("ix_gps_telemetry_recorded_at", "gps_telemetry", ["recorded_at"]),
    ("ix_eta_snapshots_trip_computed", "eta_snapshots", ["trip_id", "computed_at"]),
    ("ix_eta_snapshots_computed_at", "eta_snapshots", ["computed_at"]),
    ("ix_invoices_status", "invoices", ["status"]),
    ("ix_invoices_due_date", "invoices", ["due_date"]),
    ("ix_payments_paid_at", "payments", ["paid_at"]),
    ("ix_optimization_jobs_requested_by_user_id", "optimization_jobs", ["requested_by_user_id"]),
    ("ix_notifications_recipient_read", "notifications", ["recipient_user_id", "read_at"]),
]

_CHECK_CONSTRAINTS = [
    ("hubs", "ck_hubs_dock_bays_positive", "dock_bays >= 1"),
    ("hubs", "ck_hubs_storage_weight_positive", "storage_weight_kg > 0"),
    ("hubs", "ck_hubs_storage_volume_positive", "storage_volume_cbm > 0"),
    ("vehicles", "ck_vehicles_max_weight_positive", "max_weight_kg > 0"),
    ("vehicles", "ck_vehicles_max_volume_positive", "max_volume_cbm > 0"),
    ("vehicle_maintenance_logs", "ck_vehicle_maintenance_cost_nonneg", "cost_amount >= 0"),
    ("shipments", "ck_shipments_weight_positive", "weight_kg > 0"),
    ("shipments", "ck_shipments_volume_positive", "volume_cbm > 0"),
    ("shipments", "ck_shipments_declared_value_nonneg", "declared_value >= 0"),
    ("invoices", "ck_invoices_subtotal_nonneg", "subtotal_amount >= 0"),
    ("invoices", "ck_invoices_tax_nonneg", "tax_amount >= 0"),
    ("invoices", "ck_invoices_total_nonneg", "total_amount >= 0"),
    ("payments", "ck_payments_amount_positive", "amount > 0"),
    ("expenses", "ck_expenses_amount_nonneg", "amount >= 0"),
]


def upgrade() -> None:
    for idx_name, table_name, columns in _INDEXES:
        op.create_index(idx_name, table_name, columns)

    for table_name, constraint_name, condition in _CHECK_CONSTRAINTS:
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.create_check_constraint(constraint_name, condition)


def downgrade() -> None:
    for table_name, constraint_name, _condition in reversed(_CHECK_CONSTRAINTS):
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.drop_constraint(constraint_name, type_="check")

    for idx_name, table_name, _columns in reversed(_INDEXES):
        op.drop_index(idx_name, table_name=table_name)
