"""Runtime settings for the Maple Core Banking mock API.

Values come from environment variables, falling back to api/.env (written by
setup.ps1 with random keys). Nothing secret is hard-coded in the source.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _get(name: str, default: str, dotenv: dict[str, str]) -> str:
    return os.environ.get(name, dotenv.get(name, default))


@dataclass
class Settings:
    db_path: Path
    api_keys: dict[str, str]          # role -> key
    desk_user: str
    desk_password: str
    desk_session_minutes: int
    chaos_rate: float                  # 0..1 chance an /api/v1 call returns 503
    chaos_latency_ms: int
    desk_chaos_rate: float             # 0..1 chance a Loan Desk page shows a system error
    roles: dict[str, set[str]] = field(default_factory=dict)


ROLE_PERMISSIONS: dict[str, set[str]] = {
    "bot": {"customers:read", "applications:create", "applications:read", "applications:route", "reports:read"},
    "reviewer": {"customers:read", "applications:read", "applications:decide"},
    "auditor": {"applications:read", "reports:read", "audit:read"},
    "admin": {"admin:chaos", "audit:read", "reports:read", "applications:read"},
}


def load_settings() -> Settings:
    dotenv = _load_dotenv(Path(os.environ.get("MAPLE_ENV_FILE", API_DIR / ".env")))
    keys = {
        "bot": _get("MAPLE_BOT_KEY", "dev-bot-key-change-me", dotenv),
        "reviewer": _get("MAPLE_REVIEWER_KEY", "dev-reviewer-key-change-me", dotenv),
        "auditor": _get("MAPLE_AUDITOR_KEY", "dev-auditor-key-change-me", dotenv),
        "admin": _get("MAPLE_ADMIN_KEY", "dev-admin-key-change-me", dotenv),
    }
    return Settings(
        db_path=Path(_get("MAPLE_DB_PATH", str(API_DIR / "data" / "maple.db"), dotenv)),
        api_keys=keys,
        desk_user=_get("MAPLE_DESK_USER", "maplebot", dotenv),
        desk_password=_get("MAPLE_DESK_PASSWORD", "dev-desk-password-change-me", dotenv),
        desk_session_minutes=int(_get("MAPLE_DESK_SESSION_MINUTES", "15", dotenv)),
        chaos_rate=float(_get("MAPLE_CHAOS_RATE", "0", dotenv)),
        chaos_latency_ms=int(_get("MAPLE_CHAOS_LATENCY_MS", "0", dotenv)),
        desk_chaos_rate=float(_get("MAPLE_DESK_CHAOS_RATE", "0", dotenv)),
        roles=ROLE_PERMISSIONS,
    )
