"""Authentication business logic: sessions, lockout, rotation, reuse detection, resets, and audits."""

from datetime import timedelta
from typing import Optional
from uuid import UUID, uuid4

import jwt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.email_service import send_email
from app.core.enums import RoleName
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    ensure_utc,
    generate_opaque_token,
    hash_password,
    hash_token,
    mask_email,
    utc_now,
    verify_password,
)
from app.models.identity import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import (
    AcceptInviteRequest,
    ChangePasswordRequest,
    ProfileUpdateRequest,
    SessionListResponse,
    SessionResponse,
    TokenResponse,
    UserProfile,
)

# Precomputed dummy hash to keep unknown-email password checks consistent in timing.
_DUMMY_PASSWORD_HASH = hash_password("TransPorter-Timing-Guard-9!aZ")

_GENERIC_RESET_MESSAGE = (
    "If an active account matches that email address, password reset instructions have been prepared."
)


def _build_profile(user: User) -> UserProfile:
    role_val = user.role.name if isinstance(user.role.name, RoleName) else RoleName(user.role.name)
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=role_val,
        branch_id=user.branch_id,
        branch_name=user.branch.name if user.branch is not None else None,
        is_active=user.is_active,
        mfa_enabled=bool(user.mfa_enabled),
        last_login_at=user.last_login_at,
        password_changed_at=user.password_changed_at,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuthRepository(db)
        self.settings = get_settings()

    def _issue_pair(
        self,
        user: User,
        session_id: UUID,
        family_id: UUID,
    ) -> TokenResponse:
        role_val = user.role.name.value if isinstance(user.role.name, RoleName) else str(user.role.name)
        branch_str = str(user.branch_id) if user.branch_id else None
        access_token, _access_jti, _access_exp = create_access_token(
            subject=str(user.id),
            role=role_val,
            branch_id=branch_str,
            session_id=str(session_id),
        )
        refresh_token, refresh_jti, refresh_exp = create_refresh_token(
            subject=str(user.id),
            session_id=str(session_id),
            family_id=str(family_id),
        )
        self.repo.store_refresh_token(
            user_id=user.id,
            jti=refresh_jti,
            token_hash=hash_token(refresh_token),
            expires_at=refresh_exp,
            session_id=session_id,
            family_id=family_id,
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=_build_profile(user),
        )

    def login(
        self,
        email: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        now = utc_now()
        normalized_email = email.strip().lower()
        masked = mask_email(normalized_email)
        user = self.repo.get_user_by_email(normalized_email, for_update=True)

        if user is None:
            verify_password(password, _DUMMY_PASSWORD_HASH)
            self.repo.record_audit_event(
                event_type="LOGIN_FAILED",
                outcome="FAILURE",
                occurred_at=now,
                email_masked=masked,
                ip_address=ip_address,
                user_agent=user_agent,
                reason="unknown_account",
            )
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if user.locked_until is not None and ensure_utc(user.locked_until) > now:
            self.repo.record_audit_event(
                event_type="LOGIN_BLOCKED_LOCKED",
                outcome="FAILURE",
                occurred_at=now,
                user_id=user.id,
                email_masked=masked,
                ip_address=ip_address,
                user_agent=user_agent,
                reason="account_temporarily_locked",
            )
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account is temporarily locked due to repeated failed sign-in attempts. Please try again later.",
            )

        if not verify_password(password, user.password_hash):
            user.failed_login_attempts = int(user.failed_login_attempts or 0) + 1
            reason = "invalid_password"
            event_type = "LOGIN_FAILED"
            if user.failed_login_attempts >= self.settings.AUTH_MAX_FAILED_ATTEMPTS:
                user.locked_until = now + timedelta(minutes=self.settings.AUTH_LOCKOUT_MINUTES)
                reason = "max_failed_attempts_reached"
                event_type = "ACCOUNT_LOCKED"
            self.repo.record_audit_event(
                event_type=event_type,
                outcome="FAILURE",
                occurred_at=now,
                user_id=user.id,
                email_masked=masked,
                ip_address=ip_address,
                user_agent=user_agent,
                reason=reason,
            )
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not user.is_active:
            self.repo.record_audit_event(
                event_type="LOGIN_BLOCKED_INACTIVE",
                outcome="FAILURE",
                occurred_at=now,
                user_id=user.id,
                email_masked=masked,
                ip_address=ip_address,
                user_agent=user_agent,
                reason="account_deactivated",
            )
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated.",
            )

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = now

        session_expires = now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)
        session = self.repo.create_session(
            user_id=user.id,
            expires_at=session_expires,
            now=now,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        family_id = uuid4()
        response = self._issue_pair(user, session_id=session.id, family_id=family_id)

        self.repo.record_audit_event(
            event_type="LOGIN_SUCCESS",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            email_masked=masked,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return response

    def refresh(
        self,
        raw_refresh_token: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        now = utc_now()
        try:
            payload = decode_token(raw_refresh_token)
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            ) from exc

        if payload.get("type") != "refresh" or not payload.get("jti") or not payload.get("sub"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed refresh token.",
            )

        try:
            user_uuid = UUID(str(payload["sub"]))
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid subject identifier in refresh token.",
            ) from exc

        digest = hash_token(raw_refresh_token)
        stored = self.repo.get_refresh_token_by_hash(digest, for_update=True)
        if stored is None:
            stored = self.repo.get_refresh_token(str(payload["jti"]), for_update=True)

        if stored is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked.",
            )

        # Verify token reuse: replaying an already-rotated/revoked token revokes the entire session family.
        if stored.revoked_at is not None:
            if stored.family_id is not None:
                self.repo.revoke_token_family(stored.family_id, now)
            if stored.session_id is not None:
                sess = self.repo.get_session_by_id(stored.session_id, for_update=True)
                if sess is not None and sess.revoked_at is None:
                    self.repo.revoke_session(sess, now, reason="refresh_token_reuse_detected")
            self.repo.record_audit_event(
                event_type="REFRESH_TOKEN_REUSE_DETECTED",
                outcome="FAILURE",
                occurred_at=now,
                user_id=stored.user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                reason="replayed_revoked_refresh_token",
            )
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token reuse detected. Session has been revoked.",
            )

        if stored.user_id != user_uuid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token ownership.",
            )

        if ensure_utc(stored.expires_at) <= now:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has expired.",
            )

        session_obj = None
        if stored.session_id is not None:
            session_obj = self.repo.get_session_by_id(stored.session_id, for_update=True)
            if (
                session_obj is None
                or session_obj.revoked_at is not None
                or ensure_utc(session_obj.expires_at) <= now
            ):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session has been revoked or expired.",
                )

        user = self.repo.get_user_by_id(user_uuid)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive or no longer exists.",
            )

        if session_obj is None:
            session_obj = self.repo.create_session(
                user_id=user.id,
                expires_at=now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS),
                now=now,
                ip_address=ip_address,
                user_agent=user_agent,
            )
        else:
            session_obj.last_seen_at = now
            session_obj.expires_at = now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)

        family_id = stored.family_id or uuid4()
        new_pair = self._issue_pair(user, session_id=session_obj.id, family_id=family_id)
        new_payload = decode_token(new_pair.refresh_token)
        self.repo.revoke_refresh_token(
            token=stored,
            revoked_at=now,
            replaced_by_jti=str(new_payload["jti"]),
        )
        self.repo.record_audit_event(
            event_type="TOKEN_REFRESHED",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return new_pair

    def logout(
        self,
        raw_refresh_token: Optional[str] = None,
        session_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        now = utc_now()
        revoked_user_id = user_id
        changed = False

        if raw_refresh_token:
            try:
                payload = decode_token(raw_refresh_token)
                digest = hash_token(raw_refresh_token)
                stored = self.repo.get_refresh_token_by_hash(digest, for_update=True)
                if stored is None and payload.get("jti"):
                    stored = self.repo.get_refresh_token(str(payload["jti"]), for_update=True)
                if stored is not None:
                    revoked_user_id = stored.user_id
                    if stored.revoked_at is None:
                        self.repo.revoke_refresh_token(stored, revoked_at=now)
                        changed = True
                    if stored.session_id is not None:
                        sess = self.repo.get_session_by_id(stored.session_id, for_update=True)
                        if sess is not None and sess.revoked_at is None:
                            self.repo.revoke_session(sess, now, reason="user_logout")
                            changed = True
            except jwt.PyJWTError:
                # Never leak token validation details on logout.
                pass

        if session_id is not None:
            sess = self.repo.get_session_by_id(session_id, for_update=True)
            if sess is not None and (user_id is None or sess.user_id == user_id) and sess.revoked_at is None:
                revoked_user_id = sess.user_id
                self.repo.revoke_session(sess, now, reason="user_logout")
                self.repo.revoke_session_refresh_tokens(sess.id, now)
                changed = True

        if changed:
            self.repo.record_audit_event(
                event_type="LOGOUT",
                outcome="SUCCESS",
                occurred_at=now,
                user_id=revoked_user_id,
                actor_user_id=revoked_user_id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()

    def logout_all(
        self,
        user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        now = utc_now()
        self.repo.revoke_all_user_sessions(user_id, now, reason="logout_all_sessions")
        self.repo.revoke_all_user_refresh_tokens(user_id, now)
        self.repo.record_audit_event(
            event_type="LOGOUT_ALL",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user_id,
            actor_user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()

    def list_my_sessions(self, user_id: UUID, current_session_id: Optional[UUID]) -> SessionListResponse:
        sessions = self.repo.list_active_sessions(user_id, utc_now())
        items = [
            SessionResponse(
                id=s.id,
                ip_address=s.ip_address,
                user_agent=s.user_agent,
                created_at=s.created_at,
                last_seen_at=s.last_seen_at,
                expires_at=s.expires_at,
                is_current=(current_session_id is not None and s.id == current_session_id),
            )
            for s in sessions
        ]
        return SessionListResponse(items=items, total=len(items))

    def get_profile(self, user_id: UUID) -> UserProfile:
        user = self.repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        return _build_profile(user)

    def update_profile(
        self,
        user_id: UUID,
        payload: ProfileUpdateRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserProfile:
        user = self.repo.get_user_by_id(user_id, for_update=True)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.phone is not None:
            user.phone = payload.phone.strip() or None
        self.repo.record_audit_event(
            event_type="PROFILE_UPDATED",
            outcome="SUCCESS",
            occurred_at=utc_now(),
            user_id=user.id,
            actor_user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        refreshed = self.repo.get_user_by_id(user.id)
        return _build_profile(refreshed)

    def change_password(
        self,
        user_id: UUID,
        payload: ChangePasswordRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        now = utc_now()
        user = self.repo.get_user_by_id(user_id, for_update=True)
        if user is None or not user.is_active:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        if not verify_password(payload.current_password, user.password_hash):
            self.repo.record_audit_event(
                event_type="PASSWORD_CHANGE_FAILED",
                outcome="FAILURE",
                occurred_at=now,
                user_id=user.id,
                actor_user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
                reason="incorrect_current_password",
            )
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )

        if verify_password(payload.new_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from your current password.",
            )

        user.password_hash = hash_password(payload.new_password)
        user.password_changed_at = now
        user.failed_login_attempts = 0
        user.locked_until = None
        self.repo.revoke_all_user_sessions(user.id, now, reason="password_changed")
        self.repo.revoke_all_user_refresh_tokens(user.id, now)
        self.repo.record_audit_event(
            event_type="PASSWORD_CHANGED",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            actor_user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()

    def forgot_password(
        self,
        email: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> str:
        """Issue a single-use hashed reset token without leaking account existence."""
        now = utc_now()
        normalized = email.strip().lower()
        masked = mask_email(normalized)
        user = self.repo.get_user_by_email(normalized)

        if user is None or not user.is_active:
            self.repo.record_audit_event(
                event_type="PASSWORD_RESET_REQUESTED",
                outcome="IGNORED",
                occurred_at=now,
                email_masked=masked,
                ip_address=ip_address,
                user_agent=user_agent,
                reason="no_active_account",
            )
            self.db.commit()
            return _GENERIC_RESET_MESSAGE

        self.repo.invalidate_unused_reset_tokens(user.id, "PASSWORD_RESET", now)
        raw_token = generate_opaque_token(32)
        expires_at = now + timedelta(minutes=self.settings.PASSWORD_RESET_EXPIRE_MINUTES)
        self.repo.store_reset_token(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            purpose="PASSWORD_RESET",
            expires_at=expires_at,
            requested_ip=ip_address,
        )

        reset_link = f"{self.settings.FRONTEND_BASE_URL.rstrip('/')}/reset-password?token={raw_token}"
        delivery = send_email(
            to_address=user.email,
            subject="TransPorter Pro — Password Reset Request",
            body_text=(
                f"Hello {user.full_name},\n\n"
                "A password reset was requested for your TransPorter Pro account. "
                f"Use the link below within {self.settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes:\n\n"
                f"{reset_link}\n\n"
                "If you did not request this reset, you can safely ignore this message."
            ),
        )
        self.repo.record_audit_event(
            event_type="PASSWORD_RESET_REQUESTED",
            outcome="SUCCESS" if delivery.sent else "PENDING_PROVIDER",
            occurred_at=now,
            user_id=user.id,
            email_masked=masked,
            ip_address=ip_address,
            user_agent=user_agent,
            reason=None if delivery.sent else "email_provider_unavailable",
        )
        self.db.commit()
        return _GENERIC_RESET_MESSAGE

    def reset_password(
        self,
        raw_token: str,
        new_password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        now = utc_now()
        token_record = self.repo.get_reset_token_by_hash(
            hash_token(raw_token), purpose="PASSWORD_RESET", for_update=True
        )
        if (
            token_record is None
            or token_record.used_at is not None
            or ensure_utc(token_record.expires_at) <= now
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token is invalid or has expired.",
            )

        user = self.repo.get_user_by_id(token_record.user_id, for_update=True)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token is invalid or has expired.",
            )

        token_record.used_at = now
        user.password_hash = hash_password(new_password)
        user.password_changed_at = now
        user.failed_login_attempts = 0
        user.locked_until = None
        self.repo.revoke_all_user_sessions(user.id, now, reason="password_reset")
        self.repo.revoke_all_user_refresh_tokens(user.id, now)
        self.repo.record_audit_event(
            event_type="PASSWORD_RESET_COMPLETED",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()

    def accept_invite(
        self,
        payload: AcceptInviteRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserProfile:
        now = utc_now()
        token_record = self.repo.get_reset_token_by_hash(
            hash_token(payload.token), purpose="ACCOUNT_INVITE", for_update=True
        )
        if (
            token_record is None
            or token_record.used_at is not None
            or ensure_utc(token_record.expires_at) <= now
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invitation token is invalid or has expired.",
            )

        user = self.repo.get_user_by_id(token_record.user_id, for_update=True)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invitation token is invalid or has expired.",
            )

        token_record.used_at = now
        user.password_hash = hash_password(payload.new_password)
        user.password_changed_at = now
        user.is_active = True
        user.failed_login_attempts = 0
        user.locked_until = None
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.phone is not None:
            user.phone = payload.phone.strip() or None

        self.repo.record_audit_event(
            event_type="INVITE_ACCEPTED",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            actor_user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        refreshed = self.repo.get_user_by_id(user.id)
        return _build_profile(refreshed)
