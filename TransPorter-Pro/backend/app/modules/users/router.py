"""API v1 routes for the users module.

Keep route handlers free of direct database queries; delegate to service.py.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["Users & Roles"])
