"""Middleware that captures optional branch filtering header for global admins."""

from uuid import UUID

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class BranchContextMiddleware(BaseHTTPMiddleware):
    """Validates format of optional X-Branch-ID header before routing.

    Authorization against the user's JWT branch scope is enforced strictly
    by app.core.dependencies.get_branch_scope (never trust client headers alone).
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        raw_branch_id = request.headers.get("X-Branch-ID")
        request.state.requested_branch_id = None

        if raw_branch_id:
            try:
                UUID(raw_branch_id)
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "X-Branch-ID header must be a valid UUID."},
                )
            request.state.requested_branch_id = raw_branch_id

        return await call_next(request)
