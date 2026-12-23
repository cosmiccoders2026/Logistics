"""API v1 routes for the drivers module.

Keep route handlers free of direct database queries; delegate to service.py.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/drivers", tags=["Drivers"])
