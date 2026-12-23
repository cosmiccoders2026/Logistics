"""Phase 2 Pytest verification suite for fleet, maintenance, drivers, and assignments."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.core.enums import DriverStatus, VehicleStatus
from app.models.fleet import Driver, Vehicle
from tests.conftest import login_as


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_fleet_vehicle_crud_maintenance_and_isolation(client: TestClient, seeded_world: dict, db_session) -> None:
    pw = seeded_world["password"]
    chn_mgr_tok = login_as(client, seeded_world["chennai_manager"].email, pw)["access_token"]
    mdu_mgr_tok = login_as(client, seeded_world["madurai_manager"].email, pw)["access_token"]
    chn_ops_tok = login_as(client, seeded_world["chennai_ops"].email, pw)["access_token"]
    customer_tok = login_as(client, seeded_world["customer_user"].email, pw)["access_token"]

    chn_id = str(seeded_world["branches"]["CHN"].id)

    # Register Chennai vehicle
    v_resp = client.post(
        "/api/v1/fleet",
        headers=_auth_header(chn_mgr_tok),
        json={
            "registration_number": "tn-01-cd-4821",
            "model": "Tata Prima 5530.S",
            "body_type": "32ft Multi-Axle Container",
            "max_weight_kg": "18000.000",
            "max_volume_cbm": "68.000",
        },
    )
    assert v_resp.status_code == 201, v_resp.text
    vehicle = v_resp.json()
    assert vehicle["registration_number"] == "TN-01-CD-4821"
    assert vehicle["branch_id"] == chn_id
    assert vehicle["status"] == "AVAILABLE"
    vid = vehicle["id"]

    # Duplicate registration -> 409
    dup_resp = client.post(
        "/api/v1/fleet",
        headers=_auth_header(chn_mgr_tok),
        json={
            "registration_number": "TN-01-CD-4821",
            "model": "Duplicate",
            "body_type": "Van",
            "max_weight_kg": "1000.000",
            "max_volume_cbm": "10.000",
        },
    )
    assert dup_resp.status_code == 409

    # Cross-branch access blocked
    assert client.get(f"/api/v1/fleet/{vid}", headers=_auth_header(mdu_mgr_tok)).status_code == 403
    assert client.get(f"/api/v1/fleet/{vid}/maintenance", headers=_auth_header(mdu_mgr_tok)).status_code == 403
    assert client.get("/api/v1/fleet", headers=_auth_header(customer_tok)).status_code == 403

    # Maintenance log validation: next_service_due < service_date -> 400
    today = date.today()
    bad_maint = client.post(
        f"/api/v1/fleet/{vid}/maintenance",
        headers=_auth_header(chn_ops_tok),
        json={
            "service_date": today.isoformat(),
            "description": "Brake inspection",
            "cost_amount": "4500.00",
            "next_service_due": (today - timedelta(days=5)).isoformat(),
        },
    )
    assert bad_maint.status_code == 400

    # Valid maintenance log updates last_service_date and marks MAINTENANCE
    ok_maint = client.post(
        f"/api/v1/fleet/{vid}/maintenance",
        headers=_auth_header(chn_ops_tok),
        json={
            "service_date": today.isoformat(),
            "description": "Full oil & brake overhaul",
            "cost_amount": "12850.50",
            "odometer_km": "84210.50",
            "next_service_due": (today + timedelta(days=90)).isoformat(),
            "mark_in_maintenance": True,
        },
    )
    assert ok_maint.status_code == 201, ok_maint.text
    assert ok_maint.json()["branch_id"] == chn_id

    v_after = client.get(f"/api/v1/fleet/{vid}", headers=_auth_header(chn_mgr_tok)).json()
    assert v_after["status"] == "MAINTENANCE"
    assert v_after["last_service_date"] == today.isoformat()

    logs = client.get(f"/api/v1/fleet/{vid}/maintenance", headers=_auth_header(chn_ops_tok))
    assert logs.status_code == 200
    assert logs.json()["total"] == 1

    # Simulate ON_TRIP state -> block deactivation & maintenance transition
    from uuid import UUID
    db_vehicle = db_session.get(Vehicle, UUID(vid))
    db_vehicle.status = VehicleStatus.ON_TRIP
    db_session.commit()

    assert client.delete(f"/api/v1/fleet/{vid}", headers=_auth_header(chn_mgr_tok)).status_code == 409
    assert client.patch(
        f"/api/v1/fleet/{vid}",
        headers=_auth_header(chn_mgr_tok),
        json={"status": "AVAILABLE"},
    ).status_code == 409


def test_driver_onboarding_compliance_and_self_read(client: TestClient, seeded_world: dict) -> None:
    pw = seeded_world["password"]
    chn_mgr_tok = login_as(client, seeded_world["chennai_manager"].email, pw)["access_token"]
    mdu_mgr_tok = login_as(client, seeded_world["madurai_manager"].email, pw)["access_token"]
    driver_tok = login_as(client, seeded_world["driver_user"].email, pw)["access_token"]

    driver_user_id = str(seeded_world["driver_user"].id)
    non_driver_user_id = str(seeded_world["chennai_ops"].id)
    today = date.today()

    # Reject expired license on onboarding
    exp_resp = client.post(
        "/api/v1/drivers",
        headers=_auth_header(chn_mgr_tok),
        json={
            "employee_code": "DRV-EXP",
            "full_name": "Expired Driver",
            "phone": "+91 98400 00001",
            "license_number": "TN01-EXP-0001",
            "license_expiry_date": (today - timedelta(days=1)).isoformat(),
        },
    )
    assert exp_resp.status_code == 400

    # Reject linking non-DRIVER user account
    bad_user_resp = client.post(
        "/api/v1/drivers",
        headers=_auth_header(chn_mgr_tok),
        json={
            "user_id": non_driver_user_id,
            "employee_code": "DRV-BAD",
            "full_name": "Wrong Role Driver",
            "phone": "+91 98400 00002",
            "license_number": "TN01-BAD-0002",
            "license_expiry_date": (today + timedelta(days=120)).isoformat(),
        },
    )
    assert bad_user_resp.status_code == 400

    # Onboard Chennai driver linked to driver_user with license expiring within 15 days
    drv_resp = client.post(
        "/api/v1/drivers",
        headers=_auth_header(chn_mgr_tok),
        json={
            "user_id": driver_user_id,
            "employee_code": "drv-101",
            "full_name": "Suresh Kumar",
            "phone": "+91 98400 11223",
            "license_number": "tn01-2026-101",
            "license_expiry_date": (today + timedelta(days=15)).isoformat(),
        },
    )
    assert drv_resp.status_code == 201, drv_resp.text
    drv = drv_resp.json()
    assert drv["employee_code"] == "DRV-101"
    assert drv["license_expired"] is False
    assert drv["license_expiring_soon"] is True
    drv_id = drv["id"]

    # Create a second Madurai driver
    mdu_drv = client.post(
        "/api/v1/drivers",
        headers=_auth_header(mdu_mgr_tok),
        json={
            "employee_code": "DRV-201",
            "full_name": "Saravanan P",
            "phone": "+91 98400 44556",
            "license_number": "TN58-2026-201",
            "license_expiry_date": (today + timedelta(days=200)).isoformat(),
        },
    )
    assert mdu_drv.status_code == 201
    mdu_drv_id = mdu_drv.json()["id"]

    # Expiring within 30 days filter returns Chennai driver
    exp_list = client.get(
        "/api/v1/drivers",
        headers=_auth_header(chn_mgr_tok),
        params={"expiring_within_days": 30},
    )
    assert exp_list.status_code == 200
    assert exp_list.json()["total"] == 1
    assert exp_list.json()["items"][0]["id"] == drv_id

    # DRIVER role can view own profile, cannot list all or view Madurai driver
    assert client.get(f"/api/v1/drivers/{drv_id}", headers=_auth_header(driver_tok)).status_code == 200
    assert client.get(f"/api/v1/drivers/{mdu_drv_id}", headers=_auth_header(driver_tok)).status_code == 403
    assert client.get("/api/v1/drivers", headers=_auth_header(driver_tok)).status_code == 403

    # Duplicate employee_code or license_number -> 409
    assert client.post(
        "/api/v1/drivers",
        headers=_auth_header(chn_mgr_tok),
        json={
            "employee_code": "DRV-101",
            "full_name": "Dup Code",
            "phone": "+91 98400 99999",
            "license_number": "TN01-NEW-999",
            "license_expiry_date": (today + timedelta(days=100)).isoformat(),
        },
    ).status_code == 409


def test_vehicle_driver_assignment_lifecycle(client: TestClient, seeded_world: dict, db_session) -> None:
    pw = seeded_world["password"]
    admin_tok = login_as(client, seeded_world["super_admin"].email, pw)["access_token"]
    chn_mgr_tok = login_as(client, seeded_world["chennai_manager"].email, pw)["access_token"]
    mdu_mgr_tok = login_as(client, seeded_world["madurai_manager"].email, pw)["access_token"]
    today = date.today()

    chn_v = client.post(
        "/api/v1/fleet",
        headers=_auth_header(chn_mgr_tok),
        json={
            "registration_number": "TN-09-BF-2190",
            "model": "Ashok Leyland 2820",
            "body_type": "24ft Closed Body",
            "max_weight_kg": "12000.000",
            "max_volume_cbm": "46.000",
        },
    ).json()
    chn_d = client.post(
        "/api/v1/drivers",
        headers=_auth_header(chn_mgr_tok),
        json={
            "employee_code": "DRV-CHN-1",
            "full_name": "Manikandan R",
            "phone": "+91 98401 11111",
            "license_number": "TN09-LIC-1001",
            "license_expiry_date": (today + timedelta(days=180)).isoformat(),
        },
    ).json()
    mdu_d = client.post(
        "/api/v1/drivers",
        headers=_auth_header(mdu_mgr_tok),
        json={
            "employee_code": "DRV-MDU-1",
            "full_name": "Murugan K",
            "phone": "+91 98401 22222",
            "license_number": "TN58-LIC-2001",
            "license_expiry_date": (today + timedelta(days=180)).isoformat(),
        },
    ).json()

    # Cross-branch assignment rejected for branch manager (403) and super admin (400)
    assert client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments",
        headers=_auth_header(chn_mgr_tok),
        json={"driver_id": mdu_d["id"]},
    ).status_code == 403
    assert client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments",
        headers=_auth_header(admin_tok),
        json={"driver_id": mdu_d["id"]},
    ).status_code == 400

    # Valid same-branch assignment transitions both to ASSIGNED
    assign_resp = client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments",
        headers=_auth_header(chn_mgr_tok),
        json={"driver_id": chn_d["id"], "notes": "Chennai line-haul shift"},
    )
    assert assign_resp.status_code == 201, assign_resp.text
    assignment_id = assign_resp.json()["id"]

    assert client.get(f"/api/v1/fleet/{chn_v['id']}", headers=_auth_header(chn_mgr_tok)).json()["status"] == "ASSIGNED"
    assert client.get(f"/api/v1/drivers/{chn_d['id']}", headers=_auth_header(chn_mgr_tok)).json()["status"] == "ASSIGNED"

    # Double assignment rejected
    assert client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments",
        headers=_auth_header(chn_mgr_tok),
        json={"driver_id": chn_d["id"]},
    ).status_code == 409

    # Release assignment with empty body -> both revert to AVAILABLE
    rel_resp = client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments/{assignment_id}/release",
        headers=_auth_header(chn_mgr_tok),
    )
    assert rel_resp.status_code == 200, rel_resp.text
    assert rel_resp.json()["released_at"] is not None
    assert client.get(f"/api/v1/fleet/{chn_v['id']}", headers=_auth_header(chn_mgr_tok)).json()["status"] == "AVAILABLE"
    assert client.get(f"/api/v1/drivers/{chn_d['id']}", headers=_auth_header(chn_mgr_tok)).json()["status"] == "AVAILABLE"

    # Double release rejected
    assert client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments/{assignment_id}/release",
        headers=_auth_header(chn_mgr_tok),
    ).status_code == 409

    # Expired driver license blocks assignment
    from uuid import UUID
    db_drv = db_session.get(Driver, UUID(chn_d["id"]))
    db_drv.license_expiry_date = today - timedelta(days=1)
    db_session.commit()

    assert client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments",
        headers=_auth_header(chn_mgr_tok),
        json={"driver_id": chn_d["id"]},
    ).status_code == 409

    # Renew license, assign, then deactivate driver -> auto-releases vehicle back to AVAILABLE
    db_drv.license_expiry_date = today + timedelta(days=365)
    db_drv.status = DriverStatus.AVAILABLE
    db_session.commit()

    reassign = client.post(
        f"/api/v1/fleet/{chn_v['id']}/assignments",
        headers=_auth_header(chn_mgr_tok),
        json={"driver_id": chn_d["id"]},
    )
    assert reassign.status_code == 201

    deact = client.delete(f"/api/v1/drivers/{chn_d['id']}", headers=_auth_header(chn_mgr_tok))
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False
    assert client.get(f"/api/v1/fleet/{chn_v['id']}", headers=_auth_header(chn_mgr_tok)).json()["status"] == "AVAILABLE"
