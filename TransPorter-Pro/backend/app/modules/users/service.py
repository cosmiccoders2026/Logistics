"""User management business logic enforcing RBAC, branch isolation, invitations, and session revocation."""

from datetime import timedelta
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import AuthenticatedContext, resolve_authorized_branch_id
from app.core.email_service import send_email
from app.core.enums import RoleName
from app.core.security import generate_opaque_token, hash_password, hash_token, mask_email, utc_now
from app.models.identity import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import (
    AuditEventListResponse,
    AuditEventResponse,
    UserCreate,
    UserInviteCreate,
    UserInviteResponse,
    UserListResponse,
    UserResponse,
    UserUpdate,
)

_BRANCH_MANAGER_ALLOWED_TARGET_ROLES = {
    RoleName.OPERATIONS_EMPLOYEE,
    RoleName.DRIVER,
    RoleName.CUSTOMER,
}


def _to_response(user: User) -> UserResponse:
    role_val = user.role.name if isinstance(user.role.name, RoleName) else RoleName(user.role.name)
    return UserResponse(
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
        locked_until=user.locked_until,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.settings = get_settings()

    def _resolve_target_branch_for_create(
        self, role: RoleName, requested_branch_id: Optional[UUID], context: AuthenticatedContext
    ) -> Optional[UUID]:
        if not context.is_super_admin:
            if role not in _BRANCH_MANAGER_ALLOWED_TARGET_ROLES:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Branch managers cannot assign administrator roles.",
                )
            target_branch_id = resolve_authorized_branch_id(context, requested_branch_id)
        else:
            target_branch_id = requested_branch_id

        if role != RoleName.SUPER_ADMIN and target_branch_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="branch_id is required for non-admin roles.",
            )

        if role == RoleName.SUPER_ADMIN and target_branch_id is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SUPER_ADMIN users must not be restricted to a single branch_id.",
            )

        if target_branch_id is not None and self.repo.get_branch_by_id(target_branch_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")

        return target_branch_id

    def _authorize_target_user(
        self, user: User, context: AuthenticatedContext, allow_self: bool = True
    ) -> RoleName:
        target_role = user.role.name if isinstance(user.role.name, RoleName) else RoleName(user.role.name)
        if not context.is_super_admin:
            if user.branch_id != context.branch_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied for this branch user.",
                )
            if target_role in {RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER} and (
                not allow_self or user.id != context.user_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Branch managers cannot modify administrator or peer manager accounts.",
                )
        return target_role

    def create_user(
        self,
        payload: UserCreate,
        context: AuthenticatedContext,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserResponse:
        target_branch_id = self._resolve_target_branch_for_create(payload.role, payload.branch_id, context)

        normalized_email = payload.email.strip().lower()
        if self.repo.get_by_email(normalized_email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            )

        role = self.repo.get_role_by_name(payload.role)
        if role is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Requested role is not configured.")

        now = utc_now()
        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip() if payload.phone else None,
            password_hash=hash_password(payload.password),
            role_id=role.id,
            branch_id=target_branch_id,
            is_active=True,
            password_changed_at=now,
        )
        try:
            self.repo.create(user)
            self.repo.record_audit_event(
                event_type="USER_CREATED",
                outcome="SUCCESS",
                occurred_at=now,
                user_id=user.id,
                actor_user_id=context.user_id,
                email_masked=mask_email(normalized_email),
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            ) from exc

        loaded = self.repo.get_by_id(user.id)
        return _to_response(loaded)

    def invite_user(
        self,
        payload: UserInviteCreate,
        context: AuthenticatedContext,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserInviteResponse:
        target_branch_id = self._resolve_target_branch_for_create(payload.role, payload.branch_id, context)

        normalized_email = payload.email.strip().lower()
        if self.repo.get_by_email(normalized_email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            )

        role = self.repo.get_role_by_name(payload.role)
        if role is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Requested role is not configured.")

        now = utc_now()
        # Generate random high-entropy placeholder hash; account remains inactive until invite is accepted.
        unusable_secret = generate_opaque_token(32)
        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip() if payload.phone else None,
            password_hash=hash_password(unusable_secret),
            role_id=role.id,
            branch_id=target_branch_id,
            is_active=False,
        )
        raw_invite = generate_opaque_token(32)
        expires_at = now + timedelta(hours=self.settings.INVITE_TOKEN_EXPIRE_HOURS)

        try:
            self.repo.create(user)
            self.repo.invalidate_unused_invite_tokens(user.id, now)
            self.repo.store_invite_token(
                user_id=user.id,
                token_hash=hash_token(raw_invite),
                expires_at=expires_at,
                requested_ip=ip_address,
            )
            invite_link = f"{self.settings.FRONTEND_BASE_URL.rstrip('/')}/accept-invite?token={raw_invite}"
            delivery = send_email(
                to_address=user.email,
                subject="You're invited to TransPorter Pro",
                body_text=(
                    f"Hello {user.full_name},\n\n"
                    "An administrator has invited you to join TransPorter Pro. "
                    f"Set your password within {self.settings.INVITE_TOKEN_EXPIRE_HOURS} hours:\n\n"
                    f"{invite_link}\n"
                ),
            )
            self.repo.record_audit_event(
                event_type="USER_INVITED",
                outcome="SUCCESS" if delivery.sent else "PENDING_PROVIDER",
                occurred_at=now,
                user_id=user.id,
                actor_user_id=context.user_id,
                email_masked=mask_email(normalized_email),
                ip_address=ip_address,
                user_agent=user_agent,
                reason=None if delivery.sent else "email_provider_unavailable",
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            ) from exc

        loaded = self.repo.get_by_id(user.id)
        return UserInviteResponse(
            user=_to_response(loaded),
            email_sent=delivery.sent,
            delivery_status=delivery.detail,
        )

    def list_users(
        self,
        context: AuthenticatedContext,
        requested_branch_id: Optional[UUID] = None,
        role: Optional[RoleName] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> UserListResponse:
        effective_branch = resolve_authorized_branch_id(context, requested_branch_id)
        items, total = self.repo.list_users(
            branch_id=effective_branch,
            role=role,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        return UserListResponse(
            items=[_to_response(u) for u in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_user(self, user_id: UUID, context: AuthenticatedContext) -> UserResponse:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        if not context.is_super_admin and user.branch_id != context.branch_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied for this branch user.")
        return _to_response(user)

    def update_user(
        self,
        user_id: UUID,
        payload: UserUpdate,
        context: AuthenticatedContext,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserResponse:
        now = utc_now()
        user = self.repo.get_by_id(user_id, for_update=True)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        target_role = self._authorize_target_user(user, context, allow_self=True)

        if payload.is_active is False and user.id == context.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Users cannot deactivate their own account.",
            )

        revoke_reason: Optional[str] = None

        if payload.role is not None and payload.role != target_role:
            if user.id == context.user_id and not context.is_super_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Users cannot modify their own role assignment.",
                )
            if not context.is_super_admin and payload.role not in _BRANCH_MANAGER_ALLOWED_TARGET_ROLES:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Branch managers cannot escalate user roles.",
                )
            if target_role == RoleName.SUPER_ADMIN and user.is_active:
                if self.repo.count_active_super_admins() <= 1:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Cannot demote the last active SUPER_ADMIN account.",
                    )
            role = self.repo.get_role_by_name(payload.role)
            if role is None:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Requested role is not configured.")
            user.role_id = role.id
            if payload.role == RoleName.SUPER_ADMIN:
                user.branch_id = None
            revoke_reason = "role_changed"

        effective_role = payload.role if payload.role is not None else target_role

        if payload.branch_id is not None and payload.branch_id != user.branch_id:
            if effective_role == RoleName.SUPER_ADMIN:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="SUPER_ADMIN users must not be restricted to a single branch_id.",
                )
            if not context.is_super_admin and payload.branch_id != context.branch_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot transfer users outside your authorized branch.",
                )
            if self.repo.get_branch_by_id(payload.branch_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
            user.branch_id = payload.branch_id
            revoke_reason = revoke_reason or "branch_changed"

        if effective_role != RoleName.SUPER_ADMIN and user.branch_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="branch_id is required for non-admin roles.",
            )

        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.phone is not None:
            user.phone = payload.phone.strip() or None

        if payload.is_active is not None:
            if payload.is_active is False:
                if target_role == RoleName.SUPER_ADMIN and user.is_active:
                    if self.repo.count_active_super_admins() <= 1:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail="Cannot deactivate the last active SUPER_ADMIN account.",
                        )
                user.is_active = False
                revoke_reason = "account_deactivated"
            else:
                user.is_active = True
                user.failed_login_attempts = 0
                user.locked_until = None

        if revoke_reason is not None:
            self.repo.revoke_all_user_sessions(user.id, now, reason=revoke_reason)
            self.repo.revoke_all_user_refresh_tokens(user.id, now)

        if revoke_reason == "account_deactivated":
            event_type = "USER_DEACTIVATED"
        elif revoke_reason == "role_changed":
            event_type = "ROLE_CHANGED"
        elif revoke_reason == "branch_changed":
            event_type = "BRANCH_CHANGED"
        elif payload.is_active is True:
            event_type = "USER_ACTIVATED"
        else:
            event_type = "USER_UPDATED"

        self.repo.record_audit_event(
            event_type=event_type,
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            actor_user_id=context.user_id,
            email_masked=mask_email(user.email),
            ip_address=ip_address,
            user_agent=user_agent,
            reason=revoke_reason,
        )
        self.db.commit()
        loaded = self.repo.get_by_id(user.id)
        return _to_response(loaded)

    def deactivate_user(
        self,
        user_id: UUID,
        context: AuthenticatedContext,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserResponse:
        return self.update_user(
            user_id,
            UserUpdate(is_active=False),
            context,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    def activate_user(
        self,
        user_id: UUID,
        context: AuthenticatedContext,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserResponse:
        return self.update_user(
            user_id,
            UserUpdate(is_active=True),
            context,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    def revoke_user_sessions(
        self,
        user_id: UUID,
        context: AuthenticatedContext,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        now = utc_now()
        user = self.repo.get_by_id(user_id, for_update=True)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        self._authorize_target_user(user, context, allow_self=True)

        self.repo.revoke_all_user_sessions(user.id, now, reason="admin_revoked_sessions")
        self.repo.revoke_all_user_refresh_tokens(user.id, now)
        self.repo.record_audit_event(
            event_type="ADMIN_SESSIONS_REVOKED",
            outcome="SUCCESS",
            occurred_at=now,
            user_id=user.id,
            actor_user_id=context.user_id,
            email_masked=mask_email(user.email),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()

    def list_user_audit_events(
        self, user_id: UUID, context: AuthenticatedContext, limit: int = 50
    ) -> AuditEventListResponse:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        self._authorize_target_user(user, context, allow_self=True)

        events = self.repo.list_audit_events_for_user(user.id, limit=limit)
        return AuditEventListResponse(
            items=[
                AuditEventResponse(
                    id=e.id,
                    event_type=e.event_type,
                    outcome=e.outcome,
                    email_masked=e.email_masked,
                    ip_address=e.ip_address,
                    reason=e.reason,
                    actor_user_id=e.actor_user_id,
                    occurred_at=e.occurred_at,
                )
                for e in events
            ],
            total=len(events),
        )
