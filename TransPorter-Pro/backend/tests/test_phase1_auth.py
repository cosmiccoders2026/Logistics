"""Phase 1 complete authentication & JWT validation tests."""

from datetime import timedelta

import jwt

from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token
from tests.conftest import login_as


def test_login_success_and_me_profile_no_sensitive_fields(client, seeded_world):
    tokens = login_as(client, seeded_world["chennai_manager"].email.upper(), seeded_world["password"])
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] == get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60
    assert "password" not in tokens["user"]
    assert "password_hash" not in tokens["user"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == seeded_world["chennai_manager"].email
    assert body["branch_name"] == "Chennai"
    assert "password_hash" not in body


def test_password_is_hashed_not_plaintext(seeded_world):
    user = seeded_world["chennai_manager"]
    assert user.password_hash != seeded_world["password"]
    assert user.password_hash.startswith("$2")


def test_login_invalid_password_returns_401(client, seeded_world):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": seeded_world["chennai_manager"].email, "password": "wrong-password-123"},
    )
    assert resp.status_code == 401


def test_login_unknown_email_returns_401(client, seeded_world):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@test.local", "password": seeded_world["password"]},
    )
    assert resp.status_code == 401


def test_login_missing_credentials_returns_422(client, seeded_world):
    assert client.post("/api/v1/auth/login", json={}).status_code == 422
    assert client.post("/api/v1/auth/login", json={"email": "a@b.com"}).status_code == 422


def test_login_rejects_inactive_user(client, seeded_world):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": seeded_world["inactive_user"].email, "password": seeded_world["password"]},
    )
    assert resp.status_code == 403


def test_missing_malformed_invalid_and_expired_access_tokens(client, seeded_world):
    user = seeded_world["chennai_manager"]
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401

    wrong_sig = jwt.encode({"sub": str(user.id), "type": "access"}, "wrong-secret-key-not-matching-12345", algorithm="HS256")
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {wrong_sig}"}).status_code == 401

    expired_token, _jti, _exp = create_access_token(
        subject=str(user.id),
        role="BRANCH_MANAGER",
        branch_id=str(user.branch_id),
        expires_delta=timedelta(seconds=-10),
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code == 401


def test_refresh_token_cannot_be_used_as_access_token_and_vice_versa(client, seeded_world):
    tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401


def test_refresh_invalid_expired_and_malformed_sub(client, seeded_world):
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": "garbage"}).status_code == 401

    expired_refresh, _jti, _exp = create_refresh_token(
        subject=str(seeded_world["super_admin"].id),
        expires_delta=timedelta(seconds=-10),
    )
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": expired_refresh}).status_code == 401

    bad_sub_refresh, _jti, _exp = create_refresh_token(subject="not-a-uuid")
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": bad_sub_refresh}).status_code == 401


def test_refresh_rotates_and_revokes_previous_token(client, seeded_world):
    tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    old_refresh = tokens["refresh_token"]

    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert rotated.status_code == 200
    assert rotated.json()["refresh_token"] != old_refresh
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh}).status_code == 401


def test_logout_revokes_refresh_token(client, seeded_world):
    tokens = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])
    assert client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}).status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401


def test_deactivating_user_revokes_active_refresh_tokens(client, seeded_world):
    ops_tokens = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])
    mgr_tokens = login_as(client, seeded_world["madurai_manager"].email, seeded_world["password"])
    mgr_headers = {"Authorization": f"Bearer {mgr_tokens['access_token']}"}

    del_resp = client.delete(f"/api/v1/users/{seeded_world['madurai_ops'].id}", headers=mgr_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["is_active"] is False

    assert client.post("/api/v1/auth/refresh", json={"refresh_token": ops_tokens["refresh_token"]}).status_code == 401
