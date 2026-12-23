"""Phase 2 Pytest verification suite for distribution hubs (/api/v1/hubs)."""

from fastapi.testclient import TestClient

from tests.conftest import login_as


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_hub_lifecycle_and_validation(client: TestClient, seeded_world: dict) -> None:
    pw = seeded_world["password"]
    admin_tok = login_as(client, seeded_world["super_admin"].email, pw)["access_token"]
    chn_id = str(seeded_world["branches"]["CHN"].id)

    # Create valid hub in Chennai
    create_resp = client.post(
        "/api/v1/hubs",
        headers=_auth_header(admin_tok),
        json={
            "branch_id": chn_id,
            "code": "hub-vel",
            "name": "Vellore Line-Haul Relay",
            "district": "Vellore",
            "hub_type": "RELAY_DEPOT",
            "dock_bays": 8,
            "storage_weight_kg": "54000.000",
            "storage_volume_cbm": "260.000",
            "latitude": "12.916517",
            "longitude": "79.132499",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    hub = create_resp.json()
    assert hub["code"] == "HUB-VEL"
    assert hub["branch_id"] == chn_id
    assert hub["is_active"] is True
    hub_id = hub["id"]

    # Duplicate code (case-insensitive) -> 409
    dup_resp = client.post(
        "/api/v1/hubs",
        headers=_auth_header(admin_tok),
        json={
            "branch_id": chn_id,
            "code": "HUB-VEL",
            "name": "Duplicate Hub",
            "district": "Vellore",
            "hub_type": "CROSS_DOCK",
            "dock_bays": 4,
            "storage_weight_kg": "10000.000",
            "storage_volume_cbm": "50.000",
        },
    )
    assert dup_resp.status_code == 409

    # Invalid coordinates / non-positive storage -> 422
    bad_resp = client.post(
        "/api/v1/hubs",
        headers=_auth_header(admin_tok),
        json={
            "branch_id": chn_id,
            "code": "HUB-BAD",
            "name": "Invalid Hub",
            "district": "Chennai",
            "hub_type": "WAREHOUSE",
            "dock_bays": 0,
            "storage_weight_kg": "-10.000",
            "storage_volume_cbm": "20.000",
            "latitude": "99.000000",
        },
    )
    assert bad_resp.status_code == 422

    # Search with SQL LIKE wildcard must not match arbitrary rows
    wildcard_resp = client.get(
        "/api/v1/hubs",
        headers=_auth_header(admin_tok),
        params={"search": "%_"},
    )
    assert wildcard_resp.status_code == 200
    assert wildcard_resp.json()["total"] == 0

    # Update hub
    patch_resp = client.patch(
        f"/api/v1/hubs/{hub_id}",
        headers=_auth_header(admin_tok),
        json={"dock_bays": 12, "name": "Vellore Upgraded Relay"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["dock_bays"] == 12
    assert patch_resp.json()["name"] == "Vellore Upgraded Relay"

    # Soft-deactivate hub
    del_resp = client.delete(f"/api/v1/hubs/{hub_id}", headers=_auth_header(admin_tok))
    assert del_resp.status_code == 200
    assert del_resp.json()["is_active"] is False


def test_hub_branch_isolation_and_rbac(client: TestClient, seeded_world: dict) -> None:
    pw = seeded_world["password"]
    chn_mgr_tok = login_as(client, seeded_world["chennai_manager"].email, pw)["access_token"]
    mdu_mgr_tok = login_as(client, seeded_world["madurai_manager"].email, pw)["access_token"]
    chn_ops_tok = login_as(client, seeded_world["chennai_ops"].email, pw)["access_token"]
    driver_tok = login_as(client, seeded_world["driver_user"].email, pw)["access_token"]
    customer_tok = login_as(client, seeded_world["customer_user"].email, pw)["access_token"]

    chn_id = str(seeded_world["branches"]["CHN"].id)
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    # Chennai manager creates hub without specifying branch_id -> auto-scoped to CHN
    chn_hub = client.post(
        "/api/v1/hubs",
        headers=_auth_header(chn_mgr_tok),
        json={
            "code": "HUB-HOS",
            "name": "Hosur Automotive Depot",
            "district": "Krishnagiri",
            "hub_type": "WAREHOUSE",
            "dock_bays": 14,
            "storage_weight_kg": "110000.000",
            "storage_volume_cbm": "540.000",
        },
    )
    assert chn_hub.status_code == 201
    assert chn_hub.json()["branch_id"] == chn_id
    chn_hub_id = chn_hub.json()["id"]

    # Chennai manager cannot create hub inside Madurai
    spoof_create = client.post(
        "/api/v1/hubs",
        headers=_auth_header(chn_mgr_tok),
        json={
            "branch_id": mdu_id,
            "code": "HUB-SPOOF",
            "name": "Spoofed Hub",
            "district": "Madurai",
            "hub_type": "SORTING_HUB",
            "dock_bays": 4,
            "storage_weight_kg": "10000.000",
            "storage_volume_cbm": "50.000",
        },
    )
    assert spoof_create.status_code == 403

    # Madurai manager cannot view, patch, deactivate, or query Chennai hub
    assert client.get(f"/api/v1/hubs/{chn_hub_id}", headers=_auth_header(mdu_mgr_tok)).status_code == 403
    assert client.patch(
        f"/api/v1/hubs/{chn_hub_id}",
        headers=_auth_header(mdu_mgr_tok),
        json={"name": "Hijacked"},
    ).status_code == 403
    assert client.delete(f"/api/v1/hubs/{chn_hub_id}", headers=_auth_header(mdu_mgr_tok)).status_code == 403
    assert client.get(
        "/api/v1/hubs",
        headers=_auth_header(mdu_mgr_tok),
        params={"branch_id": chn_id},
    ).status_code == 403

    mdu_list = client.get("/api/v1/hubs", headers=_auth_header(mdu_mgr_tok))
    assert mdu_list.status_code == 200
    assert mdu_list.json()["total"] == 0

    # Chennai manager cannot transfer own hub to Madurai
    assert client.patch(
        f"/api/v1/hubs/{chn_hub_id}",
        headers=_auth_header(chn_mgr_tok),
        json={"branch_id": mdu_id},
    ).status_code == 403

    # Operations employee can read own branch hubs, cannot create/modify/deactivate
    assert client.get("/api/v1/hubs", headers=_auth_header(chn_ops_tok)).status_code == 200
    assert client.get(f"/api/v1/hubs/{chn_hub_id}", headers=_auth_header(chn_ops_tok)).status_code == 200
    assert client.post(
        "/api/v1/hubs",
        headers=_auth_header(chn_ops_tok),
        json={
            "code": "HUB-OPS",
            "name": "Ops Hub",
            "district": "Chennai",
            "hub_type": "RELAY_DEPOT",
            "dock_bays": 2,
            "storage_weight_kg": "5000.000",
            "storage_volume_cbm": "20.000",
        },
    ).status_code == 403

    # Driver and Customer are completely blocked from /hubs
    assert client.get("/api/v1/hubs", headers=_auth_header(driver_tok)).status_code == 403
    assert client.get("/api/v1/hubs", headers=_auth_header(customer_tok)).status_code == 403
