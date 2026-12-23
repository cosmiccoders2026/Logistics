"""Shared pytest fixtures for backend unit and integration tests.

Configure test environment variables (e.g., isolated PostgreSQL test database URL
and ephemeral JWT secret) via environment or CI secrets before running pytest.
"""

import pytest


@pytest.fixture
def api_v1_prefix() -> str:
    return "/api/v1"
