"""Production database hardening tests for TransPorter Pro.

Covers:
- /api/v1/health/db readiness endpoint (200 healthy, 503 sanitized error)
- Settings production safety guards (SQLite, DEBUG, echo, SSL, JWT secret, pool bounds)
- SQLAlchemy build_engine_kwargs (pool sizing, LIFO, timeouts, UTC, sslmode)
- Database CHECK constraints across network, fleet, shipments, and finance models
- Foreign key integrity (ondelete=RESTRICT and ondelete=CASCADE)
- transaction_scope() atomic commit & rollback
- Decimal precision on Numeric columns
- lock_for_update_if_supported() dialect safety (SQLite no-op, PostgreSQL FOR UPDATE)
- API pagination upper-bound enforcement (page_size <= 100)
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as _models  # noqa: F401
from app.core.config import Settings
from app.core.enums import BranchStatus, ExpenseCategory, HubType, InvoiceStatus, LoadType, ShipmentStatus
from app.database.base import Base
from app.database.connection import (
    build_engine_kwargs,
    check_database_health,
    lock_for_update_if_supported,
    transaction_scope,
)
from app.models.finance import Expense, Invoice, InvoiceLineItem, Payment
from app.models.fleet import Vehicle, VehicleMaintenanceLog
from app.models.identity import Branch
from app.models.network import Hub
from app.models.shipments import Shipment
from tests.conftest import login_as


@pytest.fixture()
def fk_session():
    """In-memory SQLite session with PRAGMA foreign_keys=ON to enforce FK policies."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    SessionCls = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
    session = SessionCls()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _create_branch(session, code: str = "TST", name: str = "Test Branch") -> Branch:
    branch = Branch(
        code=code,
        name=name,
        region="Test Region",
        address="100 Test Way",
        status=BranchStatus.ACTIVE,
    )
    session.add(branch)
    session.flush()
    return branch


def _valid_prod_settings_kwargs() -> dict:
    return {
        "APP_ENV": "production",
        "DEBUG": False,
        "DB_ECHO_SQL": False,
        "DATABASE_URL": "postgresql+psycopg://transporter_app:strong-secret@db.internal:5432/transporter_pro",
        "DB_SSL_MODE": "require",
        "JWT_SECRET_KEY": "a" * 40,
        "REDIS_URL": "",
    }


def test_health_db_endpoint_healthy(client):
    resp = client.get("/api/v1/health/db")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "reachable"
    assert isinstance(body["latency_ms"], (int, float))


def test_health_db_endpoint_sanitized_failure(client, monkeypatch):
    def _failing_check():
        return {"status": "error", "database": "unreachable"}

    monkeypatch.setattr("app.api.v1.router.check_database_health", _failing_check)
    resp = client.get("/api/v1/health/db")
    assert resp.status_code == 503
    body = resp.json()
    assert body == {"status": "error", "database": "unreachable"}
    assert "password" not in resp.text.lower()
    assert "traceback" not in resp.text.lower()


def test_check_database_health_catches_sqlalchemy_error_without_leak():
    broken_engine = MagicMock()
    broken_engine.connect.side_effect = OperationalError(
        "SELECT 1", {}, Exception("secret-password@internal-db-host")
    )
    result = check_database_health(broken_engine)
    assert result == {"status": "error", "database": "unreachable"}
    assert "secret-password" not in str(result)
    assert "internal-db-host" not in str(result)


def test_production_settings_guards():
    valid = Settings(**_valid_prod_settings_kwargs())
    assert valid.is_production is True

    invalid_cases = [
        {"DEBUG": True},
        {"DB_ECHO_SQL": True},
        {"DATABASE_URL": "sqlite+pysqlite:///:memory:"},
        {"DB_SSL_MODE": "disable"},
        {"JWT_SECRET_KEY": "REPLACE_WITH_" + "X" * 30},
        {"JWT_SECRET_KEY": "short-secret-key-20"},
        {"DB_POOL_SIZE": 0},
        {"DB_STATEMENT_TIMEOUT_MS": 100},
    ]
    for override in invalid_cases:
        kwargs = _valid_prod_settings_kwargs()
        kwargs.update(override)
        with pytest.raises(ValidationError):
            Settings(**kwargs)


def test_build_engine_kwargs_for_postgresql():
    cfg = Settings(
        **_valid_prod_settings_kwargs(),
        DB_POOL_SIZE=15,
        DB_MAX_OVERFLOW=25,
        DB_POOL_TIMEOUT_SECONDS=20,
        DB_POOL_RECYCLE_SECONDS=900,
        DB_CONNECT_TIMEOUT_SECONDS=8,
        DB_STATEMENT_TIMEOUT_MS=15000,
    )
    kwargs = build_engine_kwargs(cfg)
    assert kwargs["pool_pre_ping"] is True
    assert kwargs["echo"] is False
    assert kwargs["pool_size"] == 15
    assert kwargs["max_overflow"] == 25
    assert kwargs["pool_timeout"] == 20
    assert kwargs["pool_recycle"] == 900
    assert kwargs["pool_use_lifo"] is True
    assert kwargs["connect_args"]["connect_timeout"] == 8
    assert "timezone=UTC" in kwargs["connect_args"]["options"]
    assert "statement_timeout=15000" in kwargs["connect_args"]["options"]
    assert kwargs["connect_args"]["sslmode"] == "require"


def test_check_constraints_reject_invalid_values(fk_session):
    branch = _create_branch(fk_session)
    fk_session.commit()

    # Hub dock bays < 1
    with pytest.raises(IntegrityError):
        fk_session.add(
            Hub(
                branch_id=branch.id,
                code="HUB-BAD",
                name="Bad Hub",
                district="North",
                hub_type=HubType.MAIN_HUB,
                dock_bays=0,
                storage_weight_kg=Decimal("100.000"),
                storage_volume_cbm=Decimal("10.000"),
            )
        )
        fk_session.commit()
    fk_session.rollback()

    # Vehicle max_weight_kg <= 0
    with pytest.raises(IntegrityError):
        fk_session.add(
            Vehicle(
                branch_id=branch.id,
                registration_number="TN-BAD-0001",
                model="Test Truck",
                body_type="Box",
                max_weight_kg=Decimal("0.000"),
                max_volume_cbm=Decimal("10.000"),
            )
        )
        fk_session.commit()
    fk_session.rollback()

    valid_vehicle = Vehicle(
        branch_id=branch.id,
        registration_number="TN-OK-0001",
        model="Test Truck",
        body_type="Box",
        max_weight_kg=Decimal("5000.000"),
        max_volume_cbm=Decimal("25.500"),
    )
    fk_session.add(valid_vehicle)
    fk_session.commit()

    # Negative maintenance cost
    with pytest.raises(IntegrityError):
        fk_session.add(
            VehicleMaintenanceLog(
                branch_id=branch.id,
                vehicle_id=valid_vehicle.id,
                service_date=date.today(),
                description="Invalid cost",
                cost_amount=Decimal("-10.00"),
            )
        )
        fk_session.commit()
    fk_session.rollback()

    # Negative shipment weight
    with pytest.raises(IntegrityError):
        fk_session.add(
            Shipment(
                branch_id=branch.id,
                tracking_id="TRK-BAD-1",
                customer_name="Acme Test",
                origin_branch_id=branch.id,
                destination_branch_id=branch.id,
                pickup_address="A",
                destination_address="B",
                load_type=LoadType.FTL,
                weight_kg=Decimal("-1.000"),
                volume_cbm=Decimal("2.000"),
                declared_value=Decimal("100.00"),
                status=ShipmentStatus.CREATED,
            )
        )
        fk_session.commit()
    fk_session.rollback()

    valid_shipment = Shipment(
        branch_id=branch.id,
        tracking_id="TRK-OK-1",
        customer_name="Acme Test",
        origin_branch_id=branch.id,
        destination_branch_id=branch.id,
        pickup_address="A",
        destination_address="B",
        load_type=LoadType.FTL,
        weight_kg=Decimal("125.455"),
        volume_cbm=Decimal("4.250"),
        declared_value=Decimal("1234.56"),
        status=ShipmentStatus.CREATED,
    )
    fk_session.add(valid_shipment)
    fk_session.commit()

    # Negative invoice total
    with pytest.raises(IntegrityError):
        fk_session.add(
            Invoice(
                branch_id=branch.id,
                invoice_number="INV-BAD-1",
                shipment_id=valid_shipment.id,
                subtotal_amount=Decimal("100.00"),
                tax_amount=Decimal("18.00"),
                total_amount=Decimal("-1.00"),
                due_date=date.today(),
                status=InvoiceStatus.ISSUED,
            )
        )
        fk_session.commit()
    fk_session.rollback()

    valid_invoice = Invoice(
        branch_id=branch.id,
        invoice_number="INV-OK-1",
        shipment_id=valid_shipment.id,
        subtotal_amount=Decimal("100.00"),
        tax_amount=Decimal("18.00"),
        total_amount=Decimal("118.00"),
        due_date=date.today(),
        status=InvoiceStatus.ISSUED,
    )
    fk_session.add(valid_invoice)
    fk_session.commit()

    # Zero payment amount (must be strictly positive)
    with pytest.raises(IntegrityError):
        fk_session.add(
            Payment(
                branch_id=branch.id,
                invoice_id=valid_invoice.id,
                amount=Decimal("0.00"),
                payment_method="bank_transfer",
                paid_at=datetime.now(timezone.utc),
            )
        )
        fk_session.commit()
    fk_session.rollback()

    # Negative expense amount
    with pytest.raises(IntegrityError):
        fk_session.add(
            Expense(
                branch_id=branch.id,
                category=ExpenseCategory.FUEL,
                amount=Decimal("-5.00"),
                incurred_on=date.today(),
            )
        )
        fk_session.commit()
    fk_session.rollback()


def test_foreign_key_restrict_and_cascade(fk_session):
    branch = _create_branch(fk_session, code="FK1", name="FK Branch")
    vehicle = Vehicle(
        branch_id=branch.id,
        registration_number="TN-FK-0001",
        model="Carrier",
        body_type="Flatbed",
        max_weight_kg=Decimal("4000.000"),
        max_volume_cbm=Decimal("18.000"),
    )
    fk_session.add(vehicle)
    fk_session.flush()

    log = VehicleMaintenanceLog(
        branch_id=branch.id,
        vehicle_id=vehicle.id,
        service_date=date.today(),
        description="Brake inspection",
        cost_amount=Decimal("250.50"),
    )
    shipment = Shipment(
        branch_id=branch.id,
        tracking_id="TRK-FK-1",
        customer_name="FK Customer",
        origin_branch_id=branch.id,
        destination_branch_id=branch.id,
        pickup_address="Origin",
        destination_address="Dest",
        load_type=LoadType.LTL,
        weight_kg=Decimal("50.125"),
        volume_cbm=Decimal("1.500"),
        declared_value=Decimal("500.00"),
        status=ShipmentStatus.CREATED,
    )
    fk_session.add_all([log, shipment])
    fk_session.flush()

    invoice = Invoice(
        branch_id=branch.id,
        invoice_number="INV-FK-1",
        shipment_id=shipment.id,
        subtotal_amount=Decimal("100.00"),
        tax_amount=Decimal("18.00"),
        total_amount=Decimal("118.00"),
        due_date=date.today(),
        status=InvoiceStatus.ISSUED,
    )
    fk_session.add(invoice)
    fk_session.flush()

    line_item = InvoiceLineItem(
        invoice_id=invoice.id,
        description="Freight charge",
        quantity=Decimal("1.000"),
        unit_price=Decimal("100.00"),
        line_total=Decimal("100.00"),
    )
    payment = Payment(
        branch_id=branch.id,
        invoice_id=invoice.id,
        amount=Decimal("118.00"),
        payment_method="upi",
        paid_at=datetime.now(timezone.utc),
    )
    fk_session.add_all([line_item, payment])
    fk_session.commit()

    # RESTRICT: deleting branch with dependent vehicle must fail
    with pytest.raises(IntegrityError):
        fk_session.delete(branch)
        fk_session.commit()
    fk_session.rollback()

    # RESTRICT: deleting invoice with dependent payment must fail
    with pytest.raises(IntegrityError):
        fk_session.delete(invoice)
        fk_session.commit()
    fk_session.rollback()

    # CASCADE: deleting vehicle removes its maintenance logs
    log_id = log.id
    fk_session.delete(vehicle)
    fk_session.commit()
    assert fk_session.get(VehicleMaintenanceLog, log_id) is None

    # CASCADE: deleting invoice without payment removes line items
    line_item_id = line_item.id
    fk_session.delete(payment)
    fk_session.commit()
    fk_session.delete(invoice)
    fk_session.commit()
    assert fk_session.get(InvoiceLineItem, line_item_id) is None


def test_transaction_scope_commit_and_rollback(fk_session):
    with transaction_scope(fk_session) as db:
        _create_branch(db, code="TX1", name="Committed Branch")

    assert fk_session.execute(select(Branch).where(Branch.code == "TX1")).scalar_one_or_none() is not None

    with pytest.raises(RuntimeError, match="boom"):
        with transaction_scope(fk_session) as db:
            _create_branch(db, code="TX2", name="Rolled Back Branch")
            raise RuntimeError("boom")

    assert fk_session.execute(select(Branch).where(Branch.code == "TX2")).scalar_one_or_none() is None


def test_decimal_precision_preserved(fk_session):
    branch = _create_branch(fk_session, code="DEC", name="Decimal Branch")
    shipment = Shipment(
        branch_id=branch.id,
        tracking_id="TRK-DEC-1",
        customer_name="Precision Corp",
        origin_branch_id=branch.id,
        destination_branch_id=branch.id,
        pickup_address="Start",
        destination_address="End",
        load_type=LoadType.LTL,
        weight_kg=Decimal("123.456"),
        volume_cbm=Decimal("0.375"),
        declared_value=Decimal("9999.99"),
        status=ShipmentStatus.CREATED,
    )
    fk_session.add(shipment)
    fk_session.commit()
    fk_session.expire_all()

    loaded = fk_session.get(Shipment, shipment.id)
    assert isinstance(loaded.weight_kg, Decimal)
    assert loaded.weight_kg == Decimal("123.456")
    assert loaded.volume_cbm == Decimal("0.375")
    assert loaded.declared_value == Decimal("9999.99")


def test_lock_for_update_dialect_behavior(fk_session):
    stmt = select(Vehicle)

    # SQLite: no-op (no WITH FOR UPDATE clause)
    sqlite_stmt = lock_for_update_if_supported(stmt, fk_session)
    assert sqlite_stmt._for_update_arg is None

    # PostgreSQL mock session: attaches FOR UPDATE
    pg_session = MagicMock()
    pg_session.get_bind.return_value.dialect.name = "postgresql"
    pg_stmt = lock_for_update_if_supported(stmt, pg_session)
    assert pg_stmt._for_update_arg is not None


def test_pagination_upper_bound_enforced(client, seeded_world):
    tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    for path in ("/api/v1/fleet/vehicles", "/api/v1/drivers", "/api/v1/hubs"):
        resp = client.get(f"{path}?page=1&page_size=500", headers=headers)
        assert resp.status_code == 422, f"{path} failed to enforce page_size upper bound: {resp.text}"
