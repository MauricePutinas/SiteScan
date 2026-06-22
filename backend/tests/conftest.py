"""Test-Setup: Mock-Modus + isolierte Temp-DB, BEVOR die App-Konfiguration laedt."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="sitescan_test_")).as_posix()

os.environ["MOCK_MODE"] = "1"
os.environ["DISABLE_BROWSER"] = "1"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp}/test.db"
os.environ["SCREENSHOT_DIR"] = f"{_tmp}/shots"
os.environ["RATE_LIMIT_PER_HOUR"] = "1000"
os.environ["GLOBAL_DAILY_CAP"] = "100000"
os.environ["PAGESPEED_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c
