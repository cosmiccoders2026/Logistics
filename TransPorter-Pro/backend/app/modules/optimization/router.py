"""API v1 routes for the optimization module.

Keep route handlers free of direct database queries; delegate to service.py.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/optimization", tags=["Optimization"])
