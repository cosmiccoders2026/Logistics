"""Standalone asynchronous background worker entrypoint with live branch-context authorization.

Dedicated to long-running and scheduled operations such as:
- Deterministic route optimization and shipment consolidation jobs
- ETA recalculation from incoming GPS telemetry
- Notification dispatch (email/SMS/webhook)
- Periodic report generation and billing settlement batches

Every job executes through execute_authorized_job(), which re-validates the actor's
live role, active status, and authorized branch against PostgreSQL before running.
"""

import logging
import signal
import time
from typing import Any, Callable, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.authorization import AuthorizedJobContext, resolve_authorized_job_context
from app.core.dependencies import AuthenticatedContext
from app.database.connection import SessionLocal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [worker] %(message)s",
)
logger = logging.getLogger(__name__)

_shutdown_requested = False


def execute_authorized_job(
    job_context: AuthorizedJobContext,
    handler: Callable[[Session, AuthenticatedContext, Optional[UUID]], Any],
    db: Optional[Session] = None,
) -> Any:
    """Execute a background job strictly inside its re-validated authenticated branch context."""
    owns_session = db is None
    session = db if db is not None else SessionLocal()
    try:
        auth_ctx, effective_branch_id = resolve_authorized_job_context(session, job_context)
        result = handler(session, auth_ctx, effective_branch_id)
        if owns_session:
            session.commit()
        return result
    except Exception:
        if owns_session:
            session.rollback()
        raise
    finally:
        if owns_session:
            session.close()


def _handle_signal(signum, _frame) -> None:
    global _shutdown_requested
    logger.info("Shutdown signal (%s) received; draining worker loop.", signum)
    _shutdown_requested = True


def run() -> None:
    """Worker main loop ready for Redis queue consumer integration."""
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    logger.info("TransPorter Pro background worker initialized (no job handlers registered yet).")
    while not _shutdown_requested:
        time.sleep(5)
    logger.info("TransPorter Pro background worker stopped cleanly.")


if __name__ == "__main__":
    run()
