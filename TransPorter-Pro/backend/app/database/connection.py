"""PostgreSQL SQLAlchemy 2.x engine, pool recovery, transaction helpers, and health checks."""

import logging
import time
from contextlib import contextmanager
from typing import Any, Dict, Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def build_engine_kwargs(cfg: Settings) -> Dict[str, Any]:
    """Construct environment-aware SQLAlchemy engine kwargs without exposing secrets."""
    kwargs: Dict[str, Any] = {
        "pool_pre_ping": True,
        "future": True,
        "echo": cfg.DB_ECHO_SQL and not cfg.is_production,
    }

    if not cfg.is_sqlite:
        connect_args: Dict[str, Any] = {
            "connect_timeout": cfg.DB_CONNECT_TIMEOUT_SECONDS,
            "options": f"-c timezone=UTC -c statement_timeout={cfg.DB_STATEMENT_TIMEOUT_MS}",
        }
        if cfg.DB_SSL_MODE:
            connect_args["sslmode"] = cfg.DB_SSL_MODE

        kwargs.update(
            {
                "pool_size": cfg.DB_POOL_SIZE,
                "max_overflow": cfg.DB_MAX_OVERFLOW,
                "pool_timeout": cfg.DB_POOL_TIMEOUT_SECONDS,
                "pool_recycle": cfg.DB_POOL_RECYCLE_SECONDS,
                "pool_use_lifo": True,
                "connect_args": connect_args,
            }
        )

    return kwargs


settings = get_settings()
engine: Engine = create_engine(settings.DATABASE_URL, **build_engine_kwargs(settings))

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@contextmanager
def transaction_scope(db: Session) -> Generator[Session, None, None]:
    """Execute a unit of work atomically, rolling back cleanly on any failure."""
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def lock_for_update_if_supported(stmt, db: Session):
    """Apply SELECT ... FOR UPDATE row locking on PostgreSQL (no-op on SQLite tests)."""
    dialect_name = db.get_bind().dialect.name if db.get_bind() is not None else ""
    if dialect_name == "postgresql":
        return stmt.with_for_update()
    return stmt


def check_database_health(target_engine: Engine | None = None) -> Dict[str, Any]:
    """Run a lightweight connectivity check without leaking credentials or host details."""
    eng = target_engine or engine
    start = time.monotonic()
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        return {"status": "ok", "database": "reachable", "latency_ms": latency_ms}
    except SQLAlchemyError as exc:
        logger.error("Database health check failed: %s", type(exc).__name__)
        return {"status": "error", "database": "unreachable"}


def dispose_engine() -> None:
    """Cleanly close all pooled connections during application shutdown."""
    engine.dispose()
