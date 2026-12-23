"""Isolated Pytest fixtures for TransPorter Pro backend verification.

Uses TEST_DATABASE_URL when provided (must include 'test' in the URL for safety),
otherwise defaults to an ephemeral in-memory SQLite database so tests NEVER touch
development or production PostgreSQL databases.
"""

import os
import secrets

# Ensure env vars exist before importing app modules.
TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")
if TEST_DB_URL != "sqlite+pysqlite:///:memory:" and "test" not in TEST_DB_URL.lower():
    raise RuntimeError("Refusing to run tests: TEST_DATABASE_URL must target an isolated test database.")

os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
os.environ["REDIS_URL"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as _models  # noqa: F401
from app.core.dependencies import get_db
from app.core.enums import BranchStatus, RoleName
from app.core.rate_limit import reset_in_memory_rate_limits
from app.core.security import hash_password
from app.database.base import Base
from app.database.seed import seed_roles
from app.main import app
from app.models.identity import Branch, User


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    reset_in_memory_rate_limits()
    yield
    reset_in_memory_rate_limits()


def _seed_test_branches(db_session: Session) -> dict[str, Branch]:
    """Create isolated branch fixtures exclusively inside ephemeral test databases."""
    specs = [
        ("CHN", "Chennai", "Test North", "Test Address 1"),
        ("MDU", "Madurai", "Test South", "Test Address 2"),
        ("CBE", "Coimbatore", "Test West", "Test Address 3"),
    ]
    out: dict[str, Branch] = {}
    for code, name, region, address in specs:
        branch = Branch(
            code=code,
            name=name,
            region=region,
            address=address,
            status=BranchStatus.ACTIVE,
        )
        db_session.add(branch)
        db_session.flush()
        out[code] = branch
    return out


@pytest.fixture(scope="function")
def db_session() -> Session:
    kwargs = {"future": True}
    if TEST_DB_URL.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        kwargs["poolclass"] = StaticPool

    engine = create_engine(TEST_DB_URL, **kwargs)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(scope="function")
def client(db_session: Session) -> TestClient:
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def seeded_world(db_session: Session):
    """Seeds 5 roles, 3 isolated test branches, and role-scoped test users."""
    roles = seed_roles(db_session)
    branches = _seed_test_branches(db_session)
    test_password = secrets.token_urlsafe(12)
    pw_hash = hash_password(test_password)

    super_admin = User(
        email="superadmin@test.local",
        full_name="Test Super Admin",
        password_hash=pw_hash,
        role_id=roles[RoleName.SUPER_ADMIN].id,
        branch_id=None,
        is_active=True,
    )
    chennai_manager = User(
        email="chennai.mgr@test.local",
        full_name="Chennai Manager",
        password_hash=pw_hash,
        role_id=roles[RoleName.BRANCH_MANAGER].id,
        branch_id=branches["CHN"].id,
        is_active=True,
    )
    madurai_manager = User(
        email="madurai.mgr@test.local",
        full_name="Madurai Manager",
        password_hash=pw_hash,
        role_id=roles[RoleName.BRANCH_MANAGER].id,
        branch_id=branches["MDU"].id,
        is_active=True,
    )
    madurai_ops = User(
        email="madurai.ops@test.local",
        full_name="Madurai Ops Employee",
        password_hash=pw_hash,
        role_id=roles[RoleName.OPERATIONS_EMPLOYEE].id,
        branch_id=branches["MDU"].id,
        is_active=True,
    )
    chennai_ops = User(
        email="chennai.ops@test.local",
        full_name="Chennai Ops Employee",
        password_hash=pw_hash,
        role_id=roles[RoleName.OPERATIONS_EMPLOYEE].id,
        branch_id=branches["CHN"].id,
        is_active=True,
    )
    madurai_peer_manager = User(
        email="madurai.mgr2@test.local",
        full_name="Madurai Peer Manager",
        password_hash=pw_hash,
        role_id=roles[RoleName.BRANCH_MANAGER].id,
        branch_id=branches["MDU"].id,
        is_active=True,
    )
    driver_user = User(
        email="driver@test.local",
        full_name="Test Driver",
        password_hash=pw_hash,
        role_id=roles[RoleName.DRIVER].id,
        branch_id=branches["CHN"].id,
        is_active=True,
    )
    customer_user = User(
        email="customer@test.local",
        full_name="Test Customer",
        password_hash=pw_hash,
        role_id=roles[RoleName.CUSTOMER].id,
        branch_id=branches["MDU"].id,
        is_active=True,
    )
    inactive_user = User(
        email="inactive@test.local",
        full_name="Inactive User",
        password_hash=pw_hash,
        role_id=roles[RoleName.OPERATIONS_EMPLOYEE].id,
        branch_id=branches["CBE"].id,
        is_active=False,
    )

    db_session.add_all(
        [
            super_admin,
            chennai_manager,
            chennai_ops,
            madurai_manager,
            madurai_peer_manager,
            madurai_ops,
            driver_user,
            customer_user,
            inactive_user,
        ]
    )
    db_session.commit()

    return {
        "password": test_password,
        "roles": roles,
        "branches": branches,
        "super_admin": super_admin,
        "chennai_manager": chennai_manager,
        "chennai_ops": chennai_ops,
        "madurai_manager": madurai_manager,
        "madurai_peer_manager": madurai_peer_manager,
        "madurai_ops": madurai_ops,
        "driver_user": driver_user,
        "customer_user": customer_user,
        "inactive_user": inactive_user,
    }


def login_as(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()
