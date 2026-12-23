"""SQLAlchemy repository for branch-isolated user persistence, invitations, sessions, and audit logs."""

from datetime import datetime
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, joinedload

from app.core.enums import RoleName
from app.database.connection import lock_for_update_if_supported
from app.models.identity import (
    AuthAuditEvent,
    Branch,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
    UserSession,
)


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID, for_update: bool = False) -> Optional[User]:
        stmt = (
            select(User)
            .options(joinedload(User.role), joinedload(User.branch))
            .where(User.id == user_id)
        )
        if for_update:
            stmt = lock_for_update_if_supported(stmt, self.db)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email.lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_role_by_name(self, name: RoleName) -> Optional[Role]:
        stmt = select(Role).where(Role.name == name)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_branch_by_id(self, branch_id: UUID) -> Optional[Branch]:
        stmt = select(Branch).where(Branch.id == branch_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def count_active_super_admins(self) -> int:
        stmt = (
            select(func.count(User.id))
            .join(Role, User.role_id == Role.id)
            .where(Role.name == RoleName.SUPER_ADMIN, User.is_active.is_(True))
        )
        return int(self.db.execute(stmt).scalar_one())

    def list_users(
        self,
        branch_id: Optional[UUID],
        role: Optional[RoleName] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[User], int]:
        base_stmt = select(User).options(joinedload(User.role), joinedload(User.branch))
        count_stmt = select(func.count(User.id))

        if branch_id is not None:
            base_stmt = base_stmt.where(User.branch_id == branch_id)
            count_stmt = count_stmt.where(User.branch_id == branch_id)

        if role is not None:
            base_stmt = base_stmt.join(Role, User.role_id == Role.id).where(Role.name == role)
            count_stmt = count_stmt.join(Role, User.role_id == Role.id).where(Role.name == role)

        if is_active is not None:
            base_stmt = base_stmt.where(User.is_active.is_(is_active))
            count_stmt = count_stmt.where(User.is_active.is_(is_active))

        if search and search.strip():
            pattern = f"%{search.strip()}%"
            cond = or_(User.email.ilike(pattern), User.full_name.ilike(pattern))
            base_stmt = base_stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        total = int(self.db.execute(count_stmt).scalar_one())
        items = list(
            self.db.execute(
                base_stmt.order_by(User.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).scalars().all()
        )
        return items, total

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def revoke_all_user_sessions(self, user_id: UUID, revoked_at: datetime, reason: str) -> int:
        stmt = (
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=revoked_at, revoked_reason=reason)
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return int(result.rowcount or 0)

    def revoke_all_user_refresh_tokens(self, user_id: UUID, revoked_at: Optional[datetime] = None) -> int:
        from app.core.security import utc_now

        ts = revoked_at or utc_now()
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=ts)
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return int(result.rowcount or 0)

    def invalidate_unused_invite_tokens(self, user_id: UUID, used_at: datetime) -> None:
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.purpose == "ACCOUNT_INVITE",
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=used_at)
        )
        self.db.execute(stmt)
        self.db.flush()

    def store_invite_token(
        self,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
        requested_ip: Optional[str] = None,
    ) -> PasswordResetToken:
        record = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            purpose="ACCOUNT_INVITE",
            expires_at=expires_at,
            requested_ip=requested_ip,
        )
        self.db.add(record)
        self.db.flush()
        return record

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

    def list_audit_events_for_user(self, user_id: UUID, limit: int = 50) -> List[AuthAuditEvent]:
        stmt = (
            select(AuthAuditEvent)
            .where(AuthAuditEvent.user_id == user_id)
            .order_by(AuthAuditEvent.occurred_at.desc())
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())
