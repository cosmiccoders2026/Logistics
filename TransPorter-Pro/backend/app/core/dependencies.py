"""Reusable FastAPI dependencies for auth, RBAC, and branch data isolation."""

from dataclasses import dataclass
from typing import Callable, Generator, Optional, Sequence
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database.connection import SessionLocal

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedContext:
    """Resolved identity and tenant scope for the current request."""

    user_id: str
    role: str
    branch_id: Optional[UUID]
    is_global_admin: bool


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional SQLAlchemy database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_context(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> AuthenticatedContext:
    """Extract and validate JWT claims into an AuthenticatedContext."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
        )

    raw_branch_id = payload.get("branch_id")
    parsed_branch_id = UUID(raw_branch_id) if raw_branch_id else None
    role = str(payload.get("role", ""))

    return AuthenticatedContext(
        user_id=str(payload["sub"]),
        role=role,
        branch_id=parsed_branch_id,
        is_global_admin=(role == "super_admin"),
    )


def require_roles(allowed_roles: Sequence[str]) -> Callable[[AuthenticatedContext], AuthenticatedContext]:
    """Enforce role-based access control (RBAC) at the route boundary."""

    def _checker(context: AuthenticatedContext = Depends(get_current_context)) -> AuthenticatedContext:
        if context.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions for this resource.",
            )
        return context

    return _checker


def get_branch_scope(
    request: Request,
    context: AuthenticatedContext = Depends(get_current_context),
) -> Optional[UUID]:
    """Resolve the effective branch scope for repository-level query isolation.

    Global admins may optionally filter by an X-Branch-ID header.
    Branch-scoped roles are strictly locked to their token's branch_id.
    """
    if context.is_global_admin:
        header_branch = getattr(request.state, "requested_branch_id", None)
        return UUID(header_branch) if header_branch else None

    if context.branch_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Branch-scoped user is missing a valid branch assignment.",
        )
    return context.branch_id
