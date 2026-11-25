import os
import sys
from pathlib import Path

import pytest

API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

# Never let tests touch the real lab database or .env
os.environ.setdefault("MAPLE_ENV_FILE", str(API_DIR / "tests" / "no.env"))

KEYS = {"bot": "test-bot", "reviewer": "test-reviewer", "auditor": "test-auditor", "admin": "test-admin"}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MAPLE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("MAPLE_BOT_KEY", KEYS["bot"])
    monkeypatch.setenv("MAPLE_REVIEWER_KEY", KEYS["reviewer"])
    monkeypatch.setenv("MAPLE_AUDITOR_KEY", KEYS["auditor"])
    monkeypatch.setenv("MAPLE_ADMIN_KEY", KEYS["admin"])
    monkeypatch.setenv("MAPLE_DESK_USER", "maplebot")
    monkeypatch.setenv("MAPLE_DESK_PASSWORD", "desk-pass")
    monkeypatch.setenv("MAPLE_CHAOS_RATE", "0")
    monkeypatch.setenv("MAPLE_DESK_CHAOS_RATE", "0")
    from fastapi.testclient import TestClient
    from maple_api.main import create_app
    return TestClient(create_app())


def h(role: str, actor: str = "pytest") -> dict:
    return {"X-API-Key": KEYS[role], "X-Actor": actor}


GOOD_APP = {
    "application_id": "MPL-260001", "customer_id": "C10001", "business_name": "Northline Bakery Ltd.",
    "amount": 120000, "term_months": 60, "annual_revenue": 480000, "purpose": "New ovens",
    "source_file": "MPL-260001.pdf",
}
