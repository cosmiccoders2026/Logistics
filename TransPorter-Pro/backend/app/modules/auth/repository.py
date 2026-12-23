"""SQLAlchemy repository for users, sessions, hashed refresh tokens, reset tokens, and auth audit logs."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.database.connection import lock_for_update_if_supported
from app.models.identity import AuthAuditEvent, PasswordResetToken, RefreshToken, User, UserSession


class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_by_email(self, email: str, for_update: bool = False) -> Optional[User]:
        stmt = (
            select(User)
            .options(joinedload(User.role), joinedload(User.branch))
            .where(User.email == email.lower())
        )
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_user_by_id(self, user_id: UUID, for_update: bool = False) -> Optional[User]:
        stmt = (
            select(User)
            .options(joinedload(User.role), joinedload(User.branch))
            .where(User.id == user_id)
        )
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def create_session(
        self,
        user_id: UUID,
        expires_at: datetime,
        now: datetime,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserSession:
        session = UserSession(
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            last_seen_at=now,
            expires_at=expires_at,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def get_session_by_id(self, session_id: UUID, for_update: bool = False) -> Optional[UserSession]:
        stmt = select(UserSession).where(UserSession.id == session_id)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_active_sessions(self, user_id: UUID, now: datetime) -> List[UserSession]:
        stmt = (
            select(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .order_by(UserSession.last_seen_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def revoke_session(self, session: UserSession, revoked_at: datetime, reason: str) -> None:
        session.revoked_at = revoked_at
        session.revoked_reason = reason
        self.db.flush()

    def revoke_all_user_sessions(self, user_id: UUID, revoked_at: datetime, reason: str) -> int:
        stmt = (
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=revoked_at, revoked_reason=reason)
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return int(result.rowcount or 0)

    def store_refresh_token(
        self,
        user_id: UUID,
        jti: str,
        expires_at: datetime,
        token_hash: Optional[str] = None,
        session_id: Optional[UUID] = None,
        family_id: Optional[UUID] = None,
    ) -> RefreshToken:
        record = RefreshToken(
            user_id=user_id,
            jti=jti,
            token_hash=token_hash,
            expires_at=expires_at,
            session_id=session_id,
            family_id=family_id,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_refresh_token(self, jti: str, for_update: bool = False) -> Optional[RefreshToken]:
        stmt = select(RefreshToken).where(RefreshToken.jti == jti)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_refresh_token_by_hash(self, token_hash: str, for_update: bool = False) -> Optional[RefreshToken]:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def revoke_refresh_token(
        self,
        token: RefreshToken,
        revoked_at: datetime,
        replaced_by_jti: Optional[str] = None,
    ) -> None:
        token.revoked_at = revoked_at
        token.replaced_by_jti = replaced_by_jti
        self.db.flush()

    def revoke_token_family(self, family_id: UUID, revoked_at: datetime) -> int:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return int(result.rowcount or 0)

    def revoke_session_refresh_tokens(self, session_id: UUID, revoked_at: datetime) -> int:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.session_id == session_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return int(result.rowcount or 0)

    def revoke_all_user_refresh_tokens(self, user_id: UUID, revoked_at: datetime) -> int:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return int(result.rowcount or 0)

    def invalidate_unused_reset_tokens(self, user_id: UUID, purpose: str, used_at: datetime) -> None:
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.purpose == purpose,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=used_at)
        )
        self.db.execute(stmt)
        self.db.flush()

    def store_reset_token(
        self,
        user_id: UUID,
        token_hash: str,
        purpose: str,
        expires_at: datetime,
        requested_ip: Optional[str] = None,
    ) -> PasswordResetToken:
        record = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            purpose=purpose,
            expires_at=expires_at,
            requested_ip=requested_ip,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_reset_token_by_hash(
        self, token_hash: str, purpose: str, for_update: bool = False
    ) -> Optional[PasswordResetToken]:
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.purpose == purpose,
        )
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def record_audit_event(
        self,
        event_type: str,
        outcome: str,
        occurred_at: datetime,
        user_id: Optional[UUID] = None,
        actor_user_id: Optional[UUID] = None,
        email_masked: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> AuthAuditEvent:
        event = AuthAuditEvent(
            user_id=user_id,
            actor_user_id=actor_user_id,
            event_type=event_type,
            outcome=outcome,
            email_masked=email_masked,
            ip_address=ip_address,
            user_agent=user_agent,
            reason=reason,
            occurred_at=occurred_at,
        )
        self.db.add(event)
        self.db.flush()
        return event
