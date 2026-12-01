"""Shared pytest fixtures using an isolated test database."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

import pytest
from fastapi.testclient import TestClient

# Configure isolated test environment before importing app modules
TEST_DB_PATH = Path("./test_jan_drishti.db")
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["APP_ENV"] = "test"
os.environ["DEMO_USER_PASSWORD"] = "TestPass#2026"
os.environ["RATE_LIMIT_PER_MINUTE"] = "2000"
os.environ["LOGIN_RATE_LIMIT_PER_MINUTE"] = "500"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.core.security import rate_limiter  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as tc:
        yield tc
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except OSError:
            pass


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    rate_limiter.reset()


def login_as(client: TestClient, username: str) -> Dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": os.environ["DEMO_USER_PASSWORD"]},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    return {
        "Authorization": f"Bearer {data['access_token']}",
        "X-CSRF-Token": data["csrf_token"],
    }
