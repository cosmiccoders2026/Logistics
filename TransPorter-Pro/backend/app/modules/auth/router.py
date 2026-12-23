"""API v1 routes for authentication, refresh-token rotation, sessions, profile, and password management."""

from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedContext, get_current_context, get_db
from app.core.rate_limit import enforce_rate_limit, get_client_ip, get_user_agent
from app.core.security import decode_token
from app.modules.auth.schemas import (
    AcceptInviteRequest,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    ProfileUpdateRequest,
    RefreshRequest,
    ResetPasswordRequest,
    SessionListResponse,
    TokenResponse,
    UserProfile,
)
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate with email and password, returning access and refresh JWTs."""
    ip = get_client_ip(request)
    enforce_rate_limit("login_ip", ip)
    enforce_rate_limit("login_email", payload.email.strip().lower())
    return AuthService(db).login(
        email=payload.email,
        password=payload.password,
        ip_address=ip,
        user_agent=get_user_agent(request),
    )


@router.post("/refresh", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def refresh_token(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Exchange a valid unrevoked refresh token for a rotated token pair."""
    ip = get_client_ip(request)
    enforce_rate_limit("refresh_ip", ip)
    return AuthService(db).refresh(
        payload.refresh_token,
        ip_address=ip,
        user_agent=get_user_agent(request),
    )


@router.post("/logout", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def logout(payload: LogoutRequest, request: Request, db: Session = Depends(get_db)) -> MessageResponse:
    """Revoke the provided refresh token and/or the caller's Bearer session."""
    session_id = None
    user_id = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        raw_access = auth_header[7:].strip()
        if raw_access:
            try:
                access_payload = decode_token(raw_access)
                if access_payload.get("type") == "access":
                    if access_payload.get("sid"):
                        session_id = UUID(str(access_payload["sid"]))
                    if access_payload.get("sub"):
                        user_id = UUID(str(access_payload["sub"]))
            except (jwt.PyJWTError, ValueError):
                # Do not fail logout or leak token validation errors.
                pass

    AuthService(db).logout(
        raw_refresh_token=payload.refresh_token,
        session_id=session_id,
        user_id=user_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="Logged out successfully.")


@router.post("/logout-all", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def logout_all(
    request: Request,
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke all active sessions and refresh tokens for the authenticated user."""
    AuthService(db).logout_all(
        user_id=context.user_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="All active sessions have been revoked.")


@router.get("/sessions", response_model=SessionListResponse, status_code=status.HTTP_200_OK)
def list_sessions(
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> SessionListResponse:
    """List the authenticated user's active sessions."""
    return AuthService(db).list_my_sessions(context.user_id, context.session_id)


@router.get("/me", response_model=UserProfile, status_code=status.HTTP_200_OK)
def get_me(
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> UserProfile:
    """Return the authenticated user's profile, role, and authorized branch."""
    return AuthService(db).get_profile(context.user_id)


@router.patch("/me", response_model=UserProfile, status_code=status.HTTP_200_OK)
def update_me(
    payload: ProfileUpdateRequest,
    request: Request,
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> UserProfile:
    """Update the authenticated user's own basic profile details."""
    return AuthService(db).update_profile(
        user_id=context.user_id,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post("/change-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Change the authenticated user's password and revoke all active sessions."""
    AuthService(db).change_password(
        user_id=context.user_id,
        payload=payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="Password changed successfully. Please sign in again.")


@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Request password reset instructions without disclosing whether the email exists."""
    ip = get_client_ip(request)
    enforce_rate_limit("forgot_ip", ip, max_requests=10, window_seconds=60)
    enforce_rate_limit("forgot_email", payload.email.strip().lower(), max_requests=5, window_seconds=60)
    message = AuthService(db).forgot_password(
        email=payload.email,
        ip_address=ip,
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail=message)


@router.post("/reset-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Complete a password reset using a valid single-use reset token."""
    ip = get_client_ip(request)
    enforce_rate_limit("reset_ip", ip, max_requests=10, window_seconds=60)
    AuthService(db).reset_password(
        raw_token=payload.token,
        new_password=payload.new_password,
        ip_address=ip,
        user_agent=get_user_agent(request),
    )
    return MessageResponse(detail="Password has been reset successfully. You may now sign in.")


@router.post("/accept-invite", response_model=UserProfile, status_code=status.HTTP_200_OK)
def accept_invite(
    payload: AcceptInviteRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> UserProfile:
    """Activate an invited account by setting its initial password."""
    ip = get_client_ip(request)
    enforce_rate_limit("invite_ip", ip, max_requests=10, window_seconds=60)
    return AuthService(db).accept_invite(
        payload=payload,
        ip_address=ip,
        user_agent=get_user_agent(request),
    )
