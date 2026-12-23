"""Phase 02 security tests: sessions, hashed refresh tokens, reuse detection, lockout, resets, invites, RBAC."""

import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_token
from app.models.identity import AuthAuditEvent, PasswordResetToken, RefreshToken
from tests.conftest import login_as


def test_jwt_contains_issuer_audience_and_session_and_rejects_wrong_claims(client, seeded_world):
    settings = get_settings()
    tokens = login_as(client, seeded_world["chennai_manager"].email, seeded_world["password"])
    payload = jwt.decode(
        tokens["access_token"],
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        audience=settings.JWT_AUDIENCE,
        issuer=settings.JWT_ISSUER,
    )
    assert payload["iss"] == settings.JWT_ISSUER
    assert payload["aud"] == settings.JWT_AUDIENCE
    assert payload["type"] == "access"
    assert payload["sid"]

    # Wrong issuer rejected
    bad_iss = jwt.encode(
        {
            **payload,
            "iss": "evil-issuer",
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_iss}"}).status_code == 401

    # Wrong audience rejected
    bad_aud = jwt.encode(
        {
            **payload,
            "aud": "wrong-audience",
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_aud}"}).status_code == 401


def test_refresh_token_stored_hashed_only_and_reuse_revokes_entire_session(client, db_session, seeded_world):
    tokens = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    old_access = tokens["access_token"]
    old_refresh = tokens["refresh_token"]

    # Ensure raw refresh JWT is NEVER stored in the database
    stored = db_session.execute(select(RefreshToken)).scalar_one()
    assert stored.token_hash == hash_token(old_refresh)
    assert stored.token_hash != old_refresh
    assert stored.session_id is not None
    assert stored.family_id is not None

    # Legitimate rotation issues a new token pair
    rot = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert rot.status_code == 200
    new_refresh = rot.json()["refresh_token"]
    new_access = rot.json()["access_token"]
    assert new_refresh != old_refresh

    # Replay the old (revoked) refresh token -> triggers family/session revocation!
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reused.status_code == 401

    # Both the newly rotated refresh token and the session's access tokens are now invalid
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code == 401

    reuse_event = db_session.execute(
        select(AuthAuditEvent).where(AuthAuditEvent.event_type == "REFRESH_TOKEN_REUSE_DETECTED")
    ).scalar_one_or_none()
    assert reuse_event is not None


def test_logout_and_logout_all_revoke_access_and_refresh_immediately(client, db_session, seeded_world):
    s1 = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])
    s2 = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])

    # List active sessions returns 2 sessions without sensitive fields
    sess_resp = client.get("/api/v1/auth/sessions", headers={"Authorization": f"Bearer {s1['access_token']}"})
    assert sess_resp.status_code == 200
    assert sess_resp.json()["total"] == 2
    assert "token_hash" not in sess_resp.text
    assert "refresh_token" not in sess_resp.text

    # Single-session logout kills s1 only
    assert client.post("/api/v1/auth/logout", json={"refresh_token": s1["refresh_token"]}).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {s1['access_token']}"}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {s2['access_token']}"}).status_code == 200

    # Logout-all kills remaining session s2 immediately
    assert client.post("/api/v1/auth/logout-all", headers={"Authorization": f"Bearer {s2['access_token']}"}).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {s2['access_token']}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": s2["refresh_token"]}).status_code == 401


def test_failed_login_attempts_trigger_temporary_lockout(client, db_session, seeded_world):
    email = seeded_world["chennai_ops"].email
    max_attempts = get_settings().AUTH_MAX_FAILED_ATTEMPTS

    for _ in range(max_attempts):
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword99!"})
        assert resp.status_code == 401

    # Even with the correct password, account is now temporarily locked (HTTP 423)
    locked = client.post("/api/v1/auth/login", json={"email": email, "password": seeded_world["password"]})
    assert locked.status_code == 423

    # Admin reactivation clears lockout cleanly
    sa = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    act = client.post(
        f"/api/v1/users/{seeded_world['chennai_ops'].id}/activate",
        headers={"Authorization": f"Bearer {sa['access_token']}"},
    )
    assert act.status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": email, "password": seeded_world["password"]}).status_code == 200


def test_login_rate_limiting_returns_429(client, seeded_world, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_MAX_REQUESTS", 5)
    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"email": "unknown@test.local", "password": "WrongPassword1!"})
        assert r.status_code == 401
    blocked = client.post("/api/v1/auth/login", json={"email": "unknown@test.local", "password": "WrongPassword1!"})
    assert blocked.status_code == 429


def test_profile_update_and_password_change_revoke_sessions(client, seeded_world):
    tokens = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # Update profile ignores any privilege-escalation fields
    upd = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"full_name": "Updated Ops Name", "phone": "+91-9000000001", "role": "SUPER_ADMIN"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Updated Ops Name"
    assert upd.json()["role"] == "OPERATIONS_EMPLOYEE"

    # Weak new password rejected by policy
    weak = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": seeded_world["password"], "new_password": "weakpassword"},
    )
    assert weak.status_code == 422

    # Valid password change succeeds and revokes current session
    new_pw = "NewStrongPass2026!"
    chg = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": seeded_world["password"], "new_password": new_pw},
    )
    assert chg.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401

    # Can sign in with new password, old password rejected
    assert client.post("/api/v1/auth/login", json={"email": seeded_world["madurai_ops"].email, "password": seeded_world["password"]}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": seeded_world["madurai_ops"].email, "password": new_pw}).status_code == 200


def test_forgot_and_reset_password_single_use_and_no_enumeration(client, db_session, seeded_world, monkeypatch):
    captured = {}

    def _capture_email(to_address: str, subject: str, body_text: str):
        from app.core.email_service import EmailDeliveryResult

        captured["to"] = to_address
        captured["body"] = body_text
        return EmailDeliveryResult(sent=True, provider="smtp-mock", detail="Captured")

    monkeypatch.setattr("app.modules.auth.service.send_email", _capture_email)

    known_email = seeded_world["driver_user"].email
    unknown_resp = client.post("/api/v1/auth/forgot-password", json={"email": "doesnotexist@test.local"})
    known_resp = client.post("/api/v1/auth/forgot-password", json={"email": known_email})
    assert unknown_resp.status_code == 200
    assert known_resp.status_code == 200
    # Responses must be identical to avoid email enumeration
    assert unknown_resp.json() == known_resp.json()

    # Extract raw token sent to mocked email transport and confirm DB stores only SHA-256 hash
    raw_token = captured["body"].split("token=")[1].splitlines()[0].strip()
    token_row = db_session.execute(select(PasswordResetToken)).scalar_one()
    assert token_row.token_hash == hash_token(raw_token)
    assert token_row.token_hash != raw_token

    # Reset succeeds once
    new_pw = "DriverResetPass99!"
    ok = client.post("/api/v1/auth/reset-password", json={"token": raw_token, "new_password": new_pw})
    assert ok.status_code == 200

    # Reusing the same reset token fails (single-use)
    reused = client.post("/api/v1/auth/reset-password", json={"token": raw_token, "new_password": "AnotherPassword99!"})
    assert reused.status_code == 400

    # New password works
    assert client.post("/api/v1/auth/login", json={"email": known_email, "password": new_pw}).status_code == 200


def test_user_invite_honest_email_status_and_accept_invite(client, db_session, seeded_world, monkeypatch):
    sa = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa_headers = {"Authorization": f"Bearer {sa['access_token']}"}
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    # Without SMTP configured, email_sent must honestly report False
    invite_resp = client.post(
        "/api/v1/users/invite",
        headers=sa_headers,
        json={
            "email": "invited.emp@test.local",
            "full_name": "Invited Employee",
            "role": "OPERATIONS_EMPLOYEE",
            "branch_id": mdu_id,
        },
    )
    assert invite_resp.status_code == 201
    body = invite_resp.json()
    assert body["email_sent"] is False
    assert body["user"]["is_active"] is False
    assert "token" not in body
    assert "invite_token" not in body
    assert "password_hash" not in body["user"]
    assert "password" not in body["user"]

    # Test real invite acceptance flow with captured SMTP dispatch
    captured = {}

    def _capture_email(to_address: str, subject: str, body_text: str):
        from app.core.email_service import EmailDeliveryResult

        captured["body"] = body_text
        return EmailDeliveryResult(sent=True, provider="smtp-mock", detail="Captured")

    monkeypatch.setattr("app.modules.users.service.send_email", _capture_email)
    invite2 = client.post(
        "/api/v1/users/invite",
        headers=sa_headers,
        json={
            "email": "invited.two@test.local",
            "full_name": "Invited Two",
            "role": "DRIVER",
            "branch_id": mdu_id,
        },
    )
    assert invite2.status_code == 201
    assert invite2.json()["email_sent"] is True
    raw_token = captured["body"].split("token=")[1].splitlines()[0].strip()

    accepted = client.post(
        "/api/v1/auth/accept-invite",
        json={"token": raw_token, "new_password": "InviteAcceptPass1!"},
    )
    assert accepted.status_code == 200
    assert accepted.json()["is_active"] is True
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "invited.two@test.local", "password": "InviteAcceptPass1!"},
    ).status_code == 200


def test_last_super_admin_protection_and_admin_revoke_sessions(client, seeded_world):
    sa = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa_headers = {"Authorization": f"Bearer {sa['access_token']}"}
    sa_id = str(seeded_world["super_admin"].id)

    # Cannot demote or deactivate the sole active SUPER_ADMIN
    assert client.patch(f"/api/v1/users/{sa_id}", headers=sa_headers, json={"role": "BRANCH_MANAGER"}).status_code == 409
    assert client.delete(f"/api/v1/users/{sa_id}", headers=sa_headers).status_code == 400

    # Force-revoke sessions for another user
    ops = login_as(client, seeded_world["madurai_ops"].email, seeded_world["password"])
    rev = client.post(f"/api/v1/users/{seeded_world['madurai_ops'].id}/revoke-sessions", headers=sa_headers)
    assert rev.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {ops['access_token']}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": ops["refresh_token"]}).status_code == 401

    # Audit events endpoint returns sanitized records
    audits = client.get(f"/api/v1/users/{seeded_world['madurai_ops'].id}/audit-events", headers=sa_headers)
    assert audits.status_code == 200
    assert audits.json()["total"] >= 1
    assert "password_hash" not in audits.text


def test_password_policy_rejects_weak_passwords_on_user_create(client, seeded_world):
    sa = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa_headers = {"Authorization": f"Bearer {sa['access_token']}"}
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    for weak_pw in ("lowercase1!", "UPPERCASE1!", "NoNumbersHere!", "NoSpecialChar1"):
        r = client.post(
            "/api/v1/users",
            headers=sa_headers,
            json={
                "email": "weak@test.local",
                "full_name": "Weak User",
                "password": weak_pw,
                "role": "CUSTOMER",
                "branch_id": mdu_id,
            },
        )
        assert r.status_code == 422, f"Expected 422 for weak password {weak_pw!r}, got {r.status_code}"


def test_bearer_only_logout_revokes_session_and_refresh_token(client, seeded_world):
    tokens = login_as(client, seeded_world["chennai_ops"].email, seeded_world["password"])
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = client.post("/api/v1/auth/logout", headers=headers, json={})
    assert resp.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401


def test_demoting_second_super_admin_requires_branch_id_and_revokes_sessions(client, seeded_world):
    sa1 = login_as(client, seeded_world["super_admin"].email, seeded_world["password"])
    sa1_headers = {"Authorization": f"Bearer {sa1['access_token']}"}
    mdu_id = str(seeded_world["branches"]["MDU"].id)

    create_resp = client.post(
        "/api/v1/users",
        headers=sa1_headers,
        json={
            "email": "second.sa@test.local",
            "full_name": "Second Super Admin",
            "password": "StrongPassword123!",
            "role": "SUPER_ADMIN",
        },
    )
    assert create_resp.status_code == 201
    sa2_id = create_resp.json()["id"]
    sa2_tokens = login_as(client, "second.sa@test.local", "StrongPassword123!")

    # Demoting without branch_id must fail cleanly
    no_branch = client.patch(
        f"/api/v1/users/{sa2_id}",
        headers=sa1_headers,
        json={"role": "BRANCH_MANAGER"},
    )
    assert no_branch.status_code == 400

    # Demoting with valid branch_id succeeds and revokes sa2's existing sessions
    ok = client.patch(
        f"/api/v1/users/{sa2_id}",
        headers=sa1_headers,
        json={"role": "BRANCH_MANAGER", "branch_id": mdu_id},
    )
    assert ok.status_code == 200
    assert ok.json()["role"] == "BRANCH_MANAGER"
    assert ok.json()["branch_id"] == mdu_id
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {sa2_tokens['access_token']}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": sa2_tokens["refresh_token"]}).status_code == 401

