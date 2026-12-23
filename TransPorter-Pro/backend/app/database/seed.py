"""Idempotent system initialization script for TransPorter Pro.

Seeds ONLY required system configuration (RBAC roles) and an optional
environment-driven initial Super Admin account. Does NOT insert sample
branches, dummy vehicles, drivers, shipments, trips, invoices, or fake GPS data.

Usage:
    python -m app.database.seed

Optional initial Super Admin (strictly from environment variables; never hardcoded):
    INITIAL_ADMIN_EMAIL=...
    INITIAL_ADMIN_PASSWORD=...   # minimum 8 characters
    INITIAL_ADMIN_NAME="System Administrator"
"""

import logging
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import RoleName
from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.models.identity import Role, User

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [seed] %(message)s")

DEFAULT_ROLES = [
    (RoleName.SUPER_ADMIN, "Global administrator across all branches."),
    (RoleName.BRANCH_MANAGER, "Full operational control within assigned branch."),
    (RoleName.OPERATIONS_EMPLOYEE, "Daily dispatch, shipment, and fleet operations inside assigned branch."),
    (RoleName.DRIVER, "Access restricted to assigned trips, stops, and delivery updates."),
    (RoleName.CUSTOMER, "Access restricted to own shipments and invoices."),
]


def seed_roles(db: Session) -> dict[RoleName, Role]:
    """Ensure the five required RBAC roles exist."""
    role_map: dict[RoleName, Role] = {}
    for role_name, desc in DEFAULT_ROLES:
        existing = db.execute(select(Role).where(Role.name == role_name)).scalar_one_or_none()
        if existing is None:
            existing = Role(name=role_name, description=desc)
            db.add(existing)
            db.flush()
            logger.info("Created role: %s", role_name.value)
        role_map[role_name] = existing
    return role_map


def seed_initial_admin(db: Session, role_map: dict[RoleName, Role]) -> None:
    """Optionally create the first SUPER_ADMIN strictly from environment variables."""
    admin_email = os.getenv("INITIAL_ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("INITIAL_ADMIN_PASSWORD", "")
    admin_name = os.getenv("INITIAL_ADMIN_NAME", "System Administrator").strip()

    if not admin_email or not admin_password:
        logger.info("Skipping initial SUPER_ADMIN creation (INITIAL_ADMIN_EMAIL / INITIAL_ADMIN_PASSWORD not set).")
        return

    if len(admin_password.strip()) < 8:
        raise ValueError("INITIAL_ADMIN_PASSWORD must be at least 8 non-whitespace characters.")

    existing = db.execute(select(User).where(User.email == admin_email)).scalar_one_or_none()
    if existing is None:
        user = User(
            email=admin_email,
            full_name=admin_name or "System Administrator",
            password_hash=hash_password(admin_password),
            role_id=role_map[RoleName.SUPER_ADMIN].id,
            branch_id=None,
            is_active=True,
        )
        db.add(user)
        db.flush()
        logger.info("Created initial SUPER_ADMIN user: %s", admin_email)


def run_seed() -> None:
    db = SessionLocal()
    try:
        role_map = seed_roles(db)
        seed_initial_admin(db, role_map)
        db.commit()
        logger.info("System initialization completed with zero sample operational records.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
