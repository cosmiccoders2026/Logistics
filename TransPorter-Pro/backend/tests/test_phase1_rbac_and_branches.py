"""Phase 1 tests: User CRUD, Branch CRUD, RBAC matrix, and bidirectional branch isolation."""

from uuid import UUID, uuid4

from tests.conftest import login_as


def test_super_admin_full_branch_lifecycle_and_duplicate_guards(client, seeded_world):
    tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = client.get("/api/v1/branches", headers=headers)
    assert resp.status_code == 200
    names = {b["name"] for b in resp.json()["items"]}
    assert {"Chennai", "Madurai", "Coimbatore"}.issubset(names)
    for b in resp.json()["items"]:
        UUID(b["id"])  # valid UUID

    # Duplicate code rejected
    dup_code = client.post(
        "/api/v1/branches",
        headers=headers,
        json={"code": "CHN", "name": "Chennai Two", "region": "North", "address": "123 Industrial Road"},
    )
    assert dup_code.status_code == 409

    # Create valid branch
    created = client.post(
        "/api/v1/branches",
        headers=headers,
        json={"code": "SLM", "name": "Salem", "region": "Central", "address": "Highway Terminal Salem"},
    )
    assert created.status_code == 201
    slm_id = created.json()["id"]

    # Regression test: renaming to existing branch name returns 409 (not 500)
    dup_rename = client.patch(f"/api/v1/branches/{slm_id}", headers=headers, json={"name": "Chennai"})
    assert dup_rename.status_code == 409

    # Invalid branch payload rejected
    invalid = client.post("/api/v1/branches", headers=headers, json={"code": "X", "name": "A"})
    assert invalid.status_code == 422

    # Soft-deactivate branch
    deact = client.delete(f"/api/v1/branches/{slm_id}", headers=headers)
    assert deact.status_code == 200
    assert deact.json()["status"] == "INACTIVE"


def test_bidirectional_branch_isolation_chennai_and_madurai(client, seeded_world):
    chn_id = str(seeded_world["branches"]["CHN"].id)
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    # Madurai -> Chennai blocked
    mdu_tokens = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])
    mdu_headers = {"Authorization": f"Bearer {mdu_tokens['access_token']}"}
    assert [b["id"] for b in client.get("/api/v1/branches", headers=mdu_headers).json()["items"]] == [mdu_id]
    assert client.get(f"/api/v1/branches/{chn_id}", headers=mdu_headers).status_code == 403
    assert client.get(f"/api/v1/branches/{chn_id}/performance", headers=mdu_headers).status_code == 403
    assert client.get(f"/api/v1/branches/{mdu_id}/performance", headers=mdu_headers).status_code == 200

    # Chennai -> Madurai blocked
    chn_tokens = login_as(client, seeded_world["chennai_ops"].email, seeded_world["password"])
    chn_headers = {"Authorization": f"Bearer {chn_tokens['access_token']}"}
    assert [b["id"] for b in client.get("/api/v1/branches", headers=chn_headers).json()["items"]] == [chn_id]
    assert client.get(f"/api/v1/branches/{mdu_id}", headers=chn_headers).status_code == 403
    assert client.get(f"/api/v1/branches/{mdu_id}/performance", headers=chn_headers).status_code == 403
    assert client.get(f"/api/v1/branches/{chn_id}/performance", headers=chn_headers).status_code == 200


def test_spoofed_branch_headers_and_query_params_rejected(client, seeded_world):
    tokens = login_as(client, seeded_world["madurai_manager"].email, seeded_world["password"])
    chennai_id = str(seeded_world["branches"]["CHN"].id)
    chennai_mgr_id = str(seeded_world["chennai_manager"].id)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    assert client.get("/api/v1/users", headers={**headers, "X-Branch-ID": chennai_id}).status_code == 403
    assert client.get(f"/api/v1/users?branch_id={chennai_id}", headers=headers).status_code == 403
    assert client.get(f"/api/v1/users/{chennai_mgr_id}", headers=headers).status_code == 403
    assert client.patch(f"/api/v1/users/{chennai_mgr_id}", headers=headers, json={"full_name": "Tampered"}).status_code == 403


def test_user_validation_and_role_guards(client, seeded_world):
    sa_tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa_headers = {"Authorization": f"Bearer {sa_tokens['access_token']}"}
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/users",
        headers=sa_headers,
        json={
            "email": seeded_world["madurai_ops"].email,
            "full_name": "Dup User",
            "password": "StrongPassword123!",
            "role": "OPERATIONS_EMPLOYEE",
            "branch_id": mdu_id,
        },
    )
    assert dup.status_code == 409

    # Invalid email, whitespace password, invalid role -> 422
    assert client.post("/api/v1/users", headers=sa_headers, json={"email": "bad", "full_name": "X", "password": "StrongPassword123!", "role": "CUSTOMER", "branch_id": mdu_id}).status_code == 422
    assert client.post("/api/v1/users", headers=sa_headers, json={"email": "ws@test.local", "full_name": "WS", "password": "        ", "role": "CUSTOMER", "branch_id": mdu_id}).status_code == 422
    assert client.post("/api/v1/users", headers=sa_headers, json={"email": "r@test.local", "full_name": "RR", "password": "StrongPassword123!", "role": "GOD_MODE", "branch_id": mdu_id}).status_code == 422

    # Non-admin without branch rejected; SUPER_ADMIN with branch rejected; unknown branch -> 404
    assert client.post("/api/v1/users", headers=sa_headers, json={"email": "nb@test.local", "full_name": "NB", "password": "StrongPassword123!", "role": "CUSTOMER"}).status_code == 400
    assert client.post("/api/v1/users", headers=sa_headers, json={"email": "sab@test.local", "full_name": "SA", "password": "StrongPassword123!", "role": "SUPER_ADMIN", "branch_id": mdu_id}).status_code == 400
    assert client.post("/api/v1/users", headers=sa_headers, json={"email": "ub@test.local", "full_name": "UB", "password": "StrongPassword123!", "role": "CUSTOMER", "branch_id": str(uuid4())}).status_code == 404

    # SUPER_ADMIN without branch permitted
    new_sa = client.post("/api/v1/users", headers=sa_headers, json={"email": "sa2@test.local", "full_name": "Second SA", "password": "StrongPassword123!", "role": "SUPER_ADMIN"})
    assert new_sa.status_code == 201
    assert new_sa.json()["branch_id"] is None


def test_branch_manager_self_and_peer_protections_and_lower_roles_blocked(client, seeded_world):
    mgr_tokens = login_as(client, seeded_world["madurai_manager"].email, seeded_world["password"])
    mgr_headers = {"Authorization": f"Bearer {mgr_tokens['access_token']}"}
    mgr_id = str(seeded_world["madurai_manager"].id)
    peer_id = str(seeded_world["madurai_peer_manager"].id)

    # Cannot deactivate self or change own role
    assert client.delete(f"/api/v1/users/{mgr_id}", headers=mgr_headers).status_code == 400
    assert client.patch(f"/api/v1/users/{mgr_id}", headers=mgr_headers, json={"role": "OPERATIONS_EMPLOYEE"}).status_code == 403

    # Cannot modify or deactivate peer BRANCH_MANAGER
    assert client.patch(f"/api/v1/users/{peer_id}", headers=mgr_headers, json={"full_name": "Hacked"}).status_code == 403
    assert client.delete(f"/api/v1/users/{peer_id}", headers=mgr_headers).status_code == 403

    # Cannot create/modify/deactivate branches
    assert client.post("/api/v1/branches", headers=mgr_headers, json={"code": "TRV", "name": "Trivandrum", "region": "SW", "address": "123 Bypass Road"}).status_code == 403
    assert client.delete(f"/api/v1/branches/{seeded_world['branches']['MDU'].id}", headers=mgr_headers).status_code == 403

    # OPERATIONS_EMPLOYEE, DRIVER, and CUSTOMER blocked from user admin endpoints
    for key in ("madurai_ops", "driver_user", "customer_user"):
        t = login_as(client, seeded_world[key].email, seeded_world["password"])
        h = {"Authorization": f"Bearer {t['access_token']}"}
        assert client.get("/api/v1/users", headers=h).status_code == 403
