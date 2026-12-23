"""Reusable FastAPI dependencies for DB sessions, JWT verification, RBAC, and branch isolation."""

from dataclasses import dataclass
from typing import Callable, Generator, Optional, Sequence
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.enums import RoleName
from app.core.security import decode_token, ensure_utc, utc_now
from app.database.connection import SessionLocal
from app.models.identity import User, UserSession

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedContext:
    """Authoritative identity and authorization scope loaded from the database."""

    user_id: UUID
    email: str
    full_name: str
    role: RoleName
    branch_id: Optional[UUID]
    is_super_admin: bool
    session_id: Optional[UUID] = None


def get_db() -> Generator[Session, None, None]:
    """Provide a SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_context(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthenticatedContext:
    """Validate Bearer JWT and hydrate authoritative role/branch scope from PostgreSQL."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_uuid = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid subject identifier in token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    session_uuid: Optional[UUID] = None
    if payload.get("sid"):
        try:
            session_uuid = UUID(str(payload["sid"]))
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid session identifier in token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    stmt = select(User).options(joinedload(User.role)).where(User.id == user_uuid)
    user = db.execute(stmt).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or no longer exists.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Reject access tokens minted prior to the user's most recent password change.
    if user.password_changed_at is not None:
        iat_raw = payload.get("iat")
        pwd_changed_ts = int(ensure_utc(user.password_changed_at).timestamp())
        if isinstance(iat_raw, (int, float)) and int(iat_raw) < pwd_changed_ts - 1:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired due to a password change. Please sign in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    # Reject access tokens bound to a revoked or expired session immediately.
    if session_uuid is not None:
        session_row = db.execute(
            select(UserSession).where(UserSession.id == session_uuid, UserSession.user_id == user.id)
        ).scalar_one_or_none()
        if (
            session_row is None
            or session_row.revoked_at is not None
            or ensure_utc(session_row.expires_at) <= utc_now()
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been revoked or expired. Please sign in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    role_enum = user.role.name if isinstance(user.role.name, RoleName) else RoleName(user.role.name)
    return AuthenticatedContext(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role_enum,
        branch_id=user.branch_id,
        is_super_admin=(role_enum == RoleName.SUPER_ADMIN),
        session_id=session_uuid,
    )


def require_roles(allowed_roles: Sequence[RoleName]) -> Callable[[AuthenticatedContext], AuthenticatedContext]:
    """Enforce role-based access control (RBAC) at the API boundary."""

    allowed_set = set(allowed_roles)

    def _checker(context: AuthenticatedContext = Depends(get_current_context)) -> AuthenticatedContext:
        if context.role not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action.",
            )
        return context

    return _checker


def resolve_authorized_branch_id(
    context: AuthenticatedContext,
    requested_branch_id: Optional[UUID] = None,
) -> Optional[UUID]:
    """Resolve authoritative branch scope.

    CRITICAL: Client-supplied branch IDs never grant authorization.
    - SUPER_ADMIN may view all branches (None) or filter to requested_branch_id.
    - Non-admin branch users are strictly bound to context.branch_id and receive
      HTTP 403 if they explicitly request another branch's UUID.
    """
    if context.is_super_admin:
        return requested_branch_id

    if context.branch_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is missing an authorized branch assignment.",
        )

    if requested_branch_id is not None and requested_branch_id != context.branch_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied for the requested branch.",
        )

    return context.branch_id


def get_branch_scope(
    request: Request,
    context: AuthenticatedContext = Depends(get_current_context),
) -> Optional[UUID]:
    """FastAPI dependency returning effective branch scope using optional X-Branch-ID filter."""
    raw_header = getattr(request.state, "requested_branch_id", None)
    requested_uuid = UUID(raw_header) if raw_header else None
    return resolve_authorized_branch_id(context, requested_uuid)
