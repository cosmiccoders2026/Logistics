"""Aggregates version 1 routers from all independent business modules."""

from fastapi import APIRouter, Response, status

from app.database.connection import check_database_health
from app.modules.auth.router import router as auth_router
from app.modules.billing.router import router as billing_router
from app.modules.branches.router import router as branches_router
from app.modules.drivers.router import router as drivers_router
from app.modules.fleet.router import router as fleet_router
from app.modules.hubs.router import router as hubs_router
from app.modules.notifications.router import router as notifications_router
from app.modules.optimization.router import router as optimization_router
from app.modules.reports.router import router as reports_router
from app.modules.shipments.router import router as shipments_router
from app.modules.tracking.router import router as tracking_router
from app.modules.trips.router import router as trips_router
from app.modules.users.router import router as users_router

api_v1_router = APIRouter()


@api_v1_router.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Lightweight liveness endpoint for load balancers and container health checks."""
    return {"status": "ok", "api_version": "v1"}


@api_v1_router.get("/health/db", tags=["System"])
def database_health_check(response: Response) -> dict[str, object]:
    """Readiness endpoint verifying live database connectivity without leaking credentials."""
    result = check_database_health()
    if result.get("status") != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result


api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(branches_router)
api_v1_router.include_router(hubs_router)
api_v1_router.include_router(fleet_router)
api_v1_router.include_router(drivers_router)
api_v1_router.include_router(shipments_router)
api_v1_router.include_router(trips_router)
api_v1_router.include_router(tracking_router)
api_v1_router.include_router(optimization_router)
api_v1_router.include_router(billing_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(reports_router)
