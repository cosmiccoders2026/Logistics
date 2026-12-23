"""Centralized Phase 03 authorization helpers reusing Phase 02 identity & audit models.

Does NOT duplicate UserSession, AuthenticatedContext, or AuthAuditEvent models.
Enforces:
- Object-level authorization for CUSTOMER and DRIVER roles.
- Explicit auditing of sensitive administrative and cross-branch actions.
- Live DB re-validation of authenticated branch context for background jobs.
"""

from dataclasses import dataclass
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import AuthenticatedContext, resolve_authorized_branch_id
from app.core.enums import RoleName
from app.core.security import mask_email, utc_now
from app.models.identity import AuthAuditEvent, User


def record_security_audit_event(
    db: Session,
    event_type: str,
    outcome: str,
    *,
    user_id: Optional[UUID] = None,
    actor_user_id: Optional[UUID] = None,
    email: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    reason: Optional[str] = None,
    commit: bool = False,
) -> AuthAuditEvent:
    """Persist an append-only security/authorization event using Phase 02 AuthAuditEvent."""
    event = AuthAuditEvent(
        user_id=user_id,
        actor_user_id=actor_user_id,
        event_type=event_type,
        outcome=outcome,
        email_masked=mask_email(email) if email else None,
        ip_address=ip_address,
        user_agent=user_agent,
        reason=(reason or "")[:255] or None,
        occurred_at=utc_now(),
    )
    db.add(event)
    if commit:
        db.commit()
    else:
        db.flush()
    return event


def assert_driver_object_access(
    context: AuthenticatedContext,
    driver_user_id: Optional[UUID],
    object_branch_id: UUID,
) -> None:
    """Enforce object-level authorization for DRIVER records and assigned resources."""
    if context.role == RoleName.DRIVER:
        if driver_user_id is None or driver_user_id != context.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Drivers may only access their own profile and assigned records.",
            )
        if context.branch_id is None or object_branch_id != context.branch_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for records outside your authorized branch.",
            )
        return

    if context.role == RoleName.CUSTOMER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customers are not permitted to access driver records.",
        )

    resolve_authorized_branch_id(context, object_branch_id)


def assert_customer_object_access(
    context: AuthenticatedContext,
    owner_user_id: Optional[UUID],
    object_branch_id: UUID,
) -> None:
    """Enforce object-level authorization for CUSTOMER-owned records (shipments, invoices, etc.)."""
    if context.role == RoleName.CUSTOMER:
        if owner_user_id is None or owner_user_id != context.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers may only access their own records.",
            )
        if context.branch_id is None or object_branch_id != context.branch_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for records outside your authorized branch.",
            )
        return

    if context.role == RoleName.DRIVER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Drivers are not permitted to access customer records.",
        )

    resolve_authorized_branch_id(context, object_branch_id)


@dataclass(frozen=True)
class AuthorizedJobContext:
    """Serializable authorization envelope attached to queued background jobs."""

    actor_user_id: UUID
    target_branch_id: Optional[UUID]
    job_name: str
    correlation_id: Optional[str] = None


def resolve_authorized_job_context(
    db: Session,
    job_context: AuthorizedJobContext,
) -> tuple[AuthenticatedContext, Optional[UUID]]:
    """Re-hydrate and strictly verify actor permissions & branch scope at worker execution time.

    Prevents stale queued jobs from executing after a user is deactivated, demoted,
    or transferred to another branch. Records AuthAuditEvent entries for denials
    and explicit SUPER_ADMIN cross-branch executions.
    """
    user = db.execute(
        select(User).options(joinedload(User.role)).where(User.id == job_context.actor_user_id)
    ).scalar_one_or_none()

    if user is None or not user.is_active:
        record_security_audit_event(
            db,
            event_type="JOB_AUTHORIZATION_DENIED",
            outcome="FAILURE",
            user_id=job_context.actor_user_id,
            actor_user_id=job_context.actor_user_id,
            reason=f"inactive_or_missing_actor:{job_context.job_name}",
            commit=True,
        )
        raise PermissionError("Background job rejected: actor account is inactive or missing.")

    role_enum = user.role.name if isinstance(user.role.name, RoleName) else RoleName(user.role.name)
    is_super_admin = role_enum == RoleName.SUPER_ADMIN

    if not is_super_admin:
        if user.branch_id is None:
            record_security_audit_event(
                db,
                event_type="JOB_AUTHORIZATION_DENIED",
                outcome="FAILURE",
                user_id=user.id,
                actor_user_id=user.id,
                email=user.email,
                reason=f"missing_branch_assignment:{job_context.job_name}",
                commit=True,
            )
            raise PermissionError("Background job rejected: actor lacks an authorized branch.")
        if job_context.target_branch_id is None or job_context.target_branch_id != user.branch_id:
            record_security_audit_event(
                db,
                event_type="JOB_AUTHORIZATION_DENIED",
                outcome="FAILURE",
                user_id=user.id,
                actor_user_id=user.id,
                email=user.email,
                reason=f"cross_branch_denied:{job_context.job_name}",
                commit=True,
            )
            raise PermissionError("Background job rejected: target branch outside actor authorization.")
        effective_branch = user.branch_id
    else:
        effective_branch = job_context.target_branch_id
        record_security_audit_event(
            db,
            event_type="JOB_CROSS_BRANCH_AUTHORIZED",
            outcome="SUCCESS",
            user_id=user.id,
            actor_user_id=user.id,
            email=user.email,
            reason=f"job={job_context.job_name};branch={effective_branch or 'ALL'}",
            commit=True,
        )

    auth_ctx = AuthenticatedContext(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role_enum,
        branch_id=user.branch_id,
        is_super_admin=is_super_admin,
    )
    return auth_ctx, effective_branch
