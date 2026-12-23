"""Safe cleanup script for removing operational/demo records from non-production databases.

Preserves:
- All database tables, schemas, and Alembic migrations
- All RBAC roles (`roles`)
- All branches (`branches`)
- All user accounts (`users`) and active sessions (`refresh_tokens`)

Usage:
    # Preview row counts without modifying anything (default):
    python -m app.database.cleanup_demo_data --dry-run

    # Delete operational records with interactive confirmation:
    python -m app.database.cleanup_demo_data --execute

    # Delete operational records non-interactively in CI/local scripts:
    python -m app.database.cleanup_demo_data --execute --confirm "DELETE DEMO DATA"
"""

import argparse
import logging
import sys
from typing import List, Tuple

from sqlalchemy import delete, func, select

from app.core.config import get_settings
from app.database.connection import SessionLocal
from app.models.finance import Expense, Invoice, InvoiceLineItem, Payment, RateCard
from app.models.fleet import Driver, Vehicle, VehicleAssignment, VehicleMaintenanceLog
from app.models.network import Hub
from app.models.notifications import Notification, NotificationPreference
from app.models.optimization import OptimizationJob
from app.models.shipments import DeliveryProof, Shipment, ShipmentEvent
from app.models.tracking import EtaSnapshot, GpsTelemetry
from app.models.trips import Trip, TripShipment, TripStop

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [cleanup] %(message)s")

CONFIRMATION_PHRASE = "DELETE DEMO DATA"

# Ordered strictly child-before-parent to satisfy foreign-key constraints.
OPERATIONAL_MODELS: List[Tuple[str, type]] = [
    ("notification_preferences", NotificationPreference),
    ("notifications", Notification),
    ("optimization_jobs", OptimizationJob),
    ("expenses", Expense),
    ("payments", Payment),
    ("invoice_line_items", InvoiceLineItem),
    ("invoices", Invoice),
    ("rate_cards", RateCard),
    ("eta_snapshots", EtaSnapshot),
    ("gps_telemetry", GpsTelemetry),
    ("trip_shipments", TripShipment),
    ("trip_stops", TripStop),
    ("trips", Trip),
    ("delivery_proofs", DeliveryProof),
    ("shipment_events", ShipmentEvent),
    ("shipments", Shipment),
    ("vehicle_assignments", VehicleAssignment),
    ("drivers", Driver),
    ("vehicle_maintenance_logs", VehicleMaintenanceLog),
    ("vehicles", Vehicle),
    ("hubs", Hub),
]


def collect_counts(db) -> List[Tuple[str, int]]:
    counts: List[Tuple[str, int]] = []
    for table_name, model in OPERATIONAL_MODELS:
        total = int(db.execute(select(func.count()).select_from(model)).scalar_one())
        counts.append((table_name, total))
    return counts


def run_cleanup(execute: bool, confirm_phrase: str | None) -> int:
    settings = get_settings()
    if settings.APP_ENV.lower() == "production":
        logger.error("Refusing to run demo cleanup against APP_ENV=production.")
        return 1

    db = SessionLocal()
    try:
        counts = collect_counts(db)
        total_rows = sum(count for _, count in counts)

        logger.info("Operational table row counts (roles, branches, and users are preserved):")
        for table_name, count in counts:
            logger.info("  %-26s %d", table_name, count)
        logger.info("Total operational rows found: %d", total_rows)

        if not execute:
            logger.info("Dry-run complete. No records were deleted.")
            return 0

        if total_rows == 0:
            logger.info("Database operational tables are already clean. Nothing to delete.")
            return 0

        provided = confirm_phrase
        if provided is None:
            if not sys.stdin.isatty():
                logger.error(
                    "Non-interactive execution requires --confirm %r.",
                    CONFIRMATION_PHRASE,
                )
                return 1
            provided = input(f"Type '{CONFIRMATION_PHRASE}' to confirm deletion: ").strip()

        if provided != CONFIRMATION_PHRASE:
            logger.warning("Confirmation phrase did not match. Aborting with no changes.")
            return 1

        for table_name, model in OPERATIONAL_MODELS:
            result = db.execute(delete(model))
            if result.rowcount:
                logger.info("Deleted %d row(s) from %s", result.rowcount, table_name)

        db.commit()
        logger.info("Cleanup committed successfully. Schema, roles, branches, and users were preserved.")
        return 0
    except Exception:
        db.rollback()
        logger.exception("Cleanup failed; transaction rolled back with no changes committed.")
        return 1
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Safely remove operational/demo rows while preserving schema, roles, branches, and users."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Inspect row counts without deleting (default).")
    mode.add_argument("--execute", action="store_true", help="Delete operational records after confirmation.")
    parser.add_argument("--confirm", type=str, default=None, help=f'Confirmation phrase ("{CONFIRMATION_PHRASE}").')
    args = parser.parse_args()

    exit_code = run_cleanup(execute=bool(args.execute), confirm_phrase=args.confirm)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
