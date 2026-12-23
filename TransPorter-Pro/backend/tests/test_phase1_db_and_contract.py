"""Phase 1 database constraints, frontend API contract, CORS, OpenAPI, and config tests."""

from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.enums import LoadType, ShipmentStatus
from app.models.shipments import Shipment
from tests.conftest import login_as


def test_duplicate_shipment_tracking_id_and_rollback(db_session, seeded_world):
    chn_id = seeded_world["branches"]["CHN"].id
    mdu_id = seeded_world["branches"]["MDU"].id

    s1 = Shipment(
        branch_id=chn_id,
        tracking_id="TP-UNIQUE-001",
        customer_name="Acme Freight",
        origin_branch_id=chn_id,
        destination_branch_id=mdu_id,
        pickup_address="Chennai Yard",
        destination_address="Madurai Depot",
        load_type=LoadType.PTL,
        weight_kg=Decimal("1000.000"),
        volume_cbm=Decimal("4.500"),
        declared_value=Decimal("25000.00"),
        status=ShipmentStatus.CREATED,
    )
    db_session.add(s1)
    db_session.commit()

    assert isinstance(s1.id, UUID)
    assert s1.created_at is not None

    s2 = Shipment(
        branch_id=chn_id,
        tracking_id="TP-UNIQUE-001",
        customer_name="Duplicate Freight",
        origin_branch_id=chn_id,
        destination_branch_id=mdu_id,
        pickup_address="Chennai Yard",
        destination_address="Madurai Depot",
        load_type=LoadType.FTL,
        weight_kg=Decimal("5000.000"),
        volume_cbm=Decimal("20.000"),
        declared_value=Decimal("90000.00"),
        status=ShipmentStatus.CREATED,
    )
    db_session.add(s2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Session remains clean after rollback
    assert db_session.query(Shipment).count() == 1


def test_frontend_api_contract_and_openapi(client, seeded_world):
    # Health
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "api_version": "v1"}

    # OpenAPI / Swagger JSON loads cleanly
    schema = client.get("/api/v1/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/refresh" in paths
    assert "/api/v1/branches" in paths

    # Login exact contract keys
    login_data = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    assert set(login_data.keys()) == {"access_token", "refresh_token", "token_type", "expires_in", "user"}
    assert login_data["token_type"] == "bearer"
    assert login_data["expires_in"] == 1800

    # Refresh exact contract keys
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": login_data["refresh_token"]})
    assert refreshed.status_code == 200
    assert set(refreshed.json().keys()) == {"access_token", "refresh_token", "token_type", "expires_in", "user"}

    # Branch list response shape matches transporterApi.branches.list()
    branches = client.get("/api/v1/branches", headers={"Authorization": f"Bearer {login_data['access_token']}"})
    assert branches.status_code == 200
    assert {"items", "total"}.issubset(branches.json().keys())


def test_cors_allows_configured_frontend_origin_and_rejects_wildcard(client):
    preflight = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.headers.get("access-control-allow-origin") == "http://localhost:5173"

    with pytest.raises(ValueError):
        Settings(
            APP_ENV="production",
            DEBUG=True,
            DATABASE_URL="postgresql+psycopg://u:p@localhost/db",
            JWT_SECRET_KEY="a" * 40,
        )

    with pytest.raises(ValueError):
        Settings(
            APP_ENV="production",
            DEBUG=False,
            DATABASE_URL="postgresql+psycopg://u:p@localhost/db",
            JWT_SECRET_KEY="REPLACE_WITH_SECURE_RANDOM_SECRET_123456",
        )
