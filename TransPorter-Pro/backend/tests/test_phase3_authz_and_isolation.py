"""Phase 03 authorization, RBAC, branch isolation, object-level access, job context, and audit tests.

Built directly on top of Phase 02 UserSession, AuthAuditEvent, and JWT sid infrastructure.
"""

from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.core.authorization import (
    AuthorizedJobContext,
    assert_customer_object_access,
    assert_driver_object_access,
)
from app.core.dependencies import AuthenticatedContext
from app.core.enums import RoleName
from app.models.identity import AuthAuditEvent
from app.workers.worker import execute_authorized_job
from tests.conftest import login_as


def test_revoked_session_blocks_all_module_endpoints(client, seeded_world):
    mgr = login_as(client, seeded_world["madurai_manager"].email, seeded_world["password"])
    headers = {"Authorization": f"Bearer {mgr['access_token']}"}

    # Sanity check: valid session reaches protected endpoints
    for path in ("/api/v1/auth/me", "/api/v1/users", "/api/v1/branches", "/api/v1/hubs", "/api/v1/fleet", "/api/v1/drivers"):
        assert client.get(path, headers=headers).status_code == 200, f"Expected 200 on {path}"

    # Revoke session via logout
    assert client.post("/api/v1/auth/logout", json={"refresh_token": mgr["refresh_token"]}).status_code == 200

    # Every protected module endpoint immediately rejects the revoked session
    for path in ("/api/v1/auth/me", "/api/v1/users", "/api/v1/branches", "/api/v1/hubs", "/api/v1/fleet", "/api/v1/drivers"):
        assert client.get(path, headers=headers).status_code == 401, f"Expected 401 after logout on {path}"


def test_spoofed_branch_header_rejected_across_all_list_endpoints(client, seeded_world):
    mdu_mgr = login_as(client, seeded_world["madurai_manager"].email, seeded_world["password"])
    chn_id = str(seeded_world["branches"]["CHN"].id)
    spoofed_headers = {
        "Authorization": f"Bearer {mdu_mgr['access_token']}",
        "X-Branch-ID": chn_id,
    }
    for path in ("/api/v1/users", "/api/v1/hubs", "/api/v1/fleet", "/api/v1/drivers"):
        resp = client.get(path, headers=spoofed_headers)
        assert resp.status_code == 403, f"Expected 403 for spoofed X-Branch-ID on {path}, got {resp.status_code}"


def test_role_change_and_branch_reassignment_revoke_sessions_and_audit(client, db_session, seeded_world):
    sa = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa_headers = {"Authorization": f"Bearer {sa['access_token']}"}
    target_user = seeded_world["madurai_ops"]
    chn_id = str(seeded_world["branches"]["CHN"].id)

    # 1. Role change immediately revokes sessions and writes ROLE_CHANGED audit event
    ops_tokens = login_as(client, target_user.email, seeded_world["password"])
    rc = client.patch(
        f"/api/v1/users/{target_user.id}",
        headers=sa_headers,
        json={"role": "BRANCH_MANAGER"},
    )
    assert rc.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {ops_tokens['access_token']}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": ops_tokens["refresh_token"]}).status_code == 401
    assert (
        db_session.execute(
            select(AuthAuditEvent).where(
                AuthAuditEvent.user_id == target_user.id,
                AuthAuditEvent.event_type == "ROLE_CHANGED",
            )
        ).scalar_one_or_none()
        is not None
    )

    # 2. Branch reassignment immediately revokes sessions and writes BRANCH_CHANGED audit event
    new_tokens = login_as(client, target_user.email, seeded_world["password"])
    bc = client.patch(
        f"/api/v1/users/{target_user.id}",
        headers=sa_headers,
        json={"branch_id": chn_id},
    )
    assert bc.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_tokens['access_token']}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]}).status_code == 401
    assert (
        db_session.execute(
            select(AuthAuditEvent).where(
                AuthAuditEvent.user_id == target_user.id,
                AuthAuditEvent.event_type == "BRANCH_CHANGED",
            )
        ).scalar_one_or_none()
        is not None
    )


def test_background_job_preserves_and_revalidates_branch_context(db_session, seeded_world):
    chn_id = seeded_world["branches"]["CHN"].id
    mdu_id = seeded_world["branches"]["MDU"].id
    mdu_ops = seeded_world["madurai_ops"]
    sa = seeded_world["super_admin"]
    inactive = seeded_world["inactive_user"]

    # Authorized same-branch job executes cleanly
    job_ok = AuthorizedJobContext(actor_user_id=mdu_ops.id, target_branch_id=mdu_id, job_name="sync_branch_kpis")
    out = execute_authorized_job(job_ok, lambda _db, ctx, b_id: (ctx.user_id, b_id), db=db_session)
    assert out == (mdu_ops.id, mdu_id)

    # Cross-branch job for non-admin is rejected and audited
    job_bad = AuthorizedJobContext(actor_user_id=mdu_ops.id, target_branch_id=chn_id, job_name="sync_branch_kpis")
    with pytest.raises(PermissionError):
        execute_authorized_job(job_bad, lambda _db, _ctx, _b: "should-not-run", db=db_session)

    # Inactive actor job is rejected and audited
    job_inactive = AuthorizedJobContext(
        actor_user_id=inactive.id,
        target_branch_id=inactive.branch_id,
        job_name="send_digest",
    )
    with pytest.raises(PermissionError):
        execute_authorized_job(job_inactive, lambda _db, _ctx, _b: "should-not-run", db=db_session)

    # SUPER_ADMIN cross-branch job succeeds and records explicit audit event
    job_sa = AuthorizedJobContext(actor_user_id=sa.id, target_branch_id=chn_id, job_name="reconcile_invoices")
    sa_out = execute_authorized_job(job_sa, lambda _db, ctx, b_id: (ctx.is_super_admin, b_id), db=db_session)
    assert sa_out == (True, chn_id)

    events = list(
        db_session.execute(
            select(AuthAuditEvent.event_type).where(
                AuthAuditEvent.event_type.in_(["JOB_AUTHORIZATION_DENIED", "JOB_CROSS_BRANCH_AUTHORIZED"])
            )
        ).scalars().all()
    )
    assert "JOB_AUTHORIZATION_DENIED" in events
    assert "JOB_CROSS_BRANCH_AUTHORIZED" in events


def test_customer_and_driver_object_level_authorization(client, seeded_world):
    chn_id = seeded_world["branches"]["CHN"].id
    mdu_id = seeded_world["branches"]["MDU"].id
    cust = seeded_world["customer_user"]
    drv = seeded_world["driver_user"]

    cust_ctx = AuthenticatedContext(
        user_id=cust.id,
        email=cust.email,
        full_name=cust.full_name,
        role=RoleName.CUSTOMER,
        branch_id=mdu_id,
        is_super_admin=False,
    )
    # Customer can access own object in own branch
    assert_customer_object_access(cust_ctx, cust.id, mdu_id)
    # Customer blocked from peer customer's object even in the same branch
    with pytest.raises(HTTPException) as exc1:
        assert_customer_object_access(cust_ctx, seeded_world["madurai_ops"].id, mdu_id)
    assert exc1.value.status_code == 403
    # Customer blocked from driver objects
    with pytest.raises(HTTPException) as exc2:
        assert_driver_object_access(cust_ctx, drv.id, chn_id)
    assert exc2.value.status_code == 403

    drv_ctx = AuthenticatedContext(
        user_id=drv.id,
        email=drv.email,
        full_name=drv.full_name,
        role=RoleName.DRIVER,
        branch_id=chn_id,
        is_super_admin=False,
    )
    # Driver can access own record in own branch
    assert_driver_object_access(drv_ctx, drv.id, chn_id)
    # Driver blocked from another driver's record or customer records
    with pytest.raises(HTTPException) as exc3:
        assert_driver_object_access(drv_ctx, seeded_world["chennai_ops"].id, chn_id)
    assert exc3.value.status_code == 403
    with pytest.raises(HTTPException) as exc4:
        assert_customer_object_access(drv_ctx, cust.id, mdu_id)
    assert exc4.value.status_code == 403


def test_branch_admin_and_cross_branch_transfers_emit_audit_events(client, db_session, seeded_world):
    sa = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa_headers = {"Authorization": f"Bearer {sa['access_token']}"}
    chn_id = str(seeded_world["branches"]["CHN"].id)
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    # Branch create, update, deactivate audited
    br = client.post(
        "/api/v1/branches",
        headers=sa_headers,
        json={"code": "TRV", "name": "Trivandrum", "region": "South", "address": "100 Harbor Rd"},
    )
    assert br.status_code == 201
    br_id = br.json()["id"]
    assert client.patch(f"/api/v1/branches/{br_id}", headers=sa_headers, json={"region": "South West"}).status_code == 200
    assert client.delete(f"/api/v1/branches/{br_id}", headers=sa_headers).status_code == 200

    # Cross-branch hub transfer audited
    hub = client.post(
        "/api/v1/hubs",
        headers=sa_headers,
        json={
            "branch_id": chn_id,
            "code": "HUB-P3",
            "name": "Phase3 Hub",
            "district": "Chennai",
            "hub_type": "CROSS_DOCK",
            "dock_bays": 4,
            "storage_weight_kg": "1000.000",
            "storage_volume_cbm": "50.000",
        },
    )
    assert hub.status_code == 201
    assert client.patch(f"/api/v1/hubs/{hub.json()['id']}", headers=sa_headers, json={"branch_id": mdu_id}).status_code == 200

    # Cross-branch vehicle transfer audited
    veh = client.post(
        "/api/v1/fleet",
        headers=sa_headers,
        json={
            "branch_id": chn_id,
            "registration_number": "TN-P3-9001",
            "model": "Carrier 10T",
            "body_type": "Box",
            "max_weight_kg": "10000.000",
            "max_volume_cbm": "45.000",
        },
    )
    assert veh.status_code == 201
    assert client.patch(f"/api/v1/fleet/{veh.json()['id']}", headers=sa_headers, json={"branch_id": mdu_id}).status_code == 200

    # Cross-branch driver transfer audited
    drv = client.post(
        "/api/v1/drivers",
        headers=sa_headers,
        json={
            "branch_id": chn_id,
            "employee_code": "DRV-P3-01",
            "full_name": "Phase3 Driver",
            "phone": "+91-9000000099",
            "license_number": "TN-DL-P3-0001",
            "license_expiry_date": (date.today() + timedelta(days=365)).isoformat(),
        },
    )
    assert drv.status_code == 201
    assert client.patch(f"/api/v1/drivers/{drv.json()['id']}", headers=sa_headers, json={"branch_id": mdu_id}).status_code == 200

    event_types = set(db_session.execute(select(AuthAuditEvent.event_type)).scalars().all())
    for expected in (
        "BRANCH_CREATED",
        "BRANCH_UPDATED",
        "BRANCH_DEACTIVATED",
        "HUB_BRANCH_TRANSFERRED",
        "VEHICLE_BRANCH_TRANSFERRED",
        "DRIVER_BRANCH_TRANSFERRED",
    ):
        assert expected in event_types, f"Missing audit event {expected}"


def test_phase2_auth_response_contract_preserved(client, seeded_world):
    tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    assert set(("access_token", "refresh_token", "token_type", "expires_in", "user")).issubset(tokens.keys())
    assert tokens["token_type"] == "bearer"
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    body = refreshed.json()
    assert set(("access_token", "refresh_token", "token_type", "expires_in", "user")).issubset(body.keys())
    assert "password_hash" not in body["user"]
    assert "mfa_secret_ref" not in body["user"]
