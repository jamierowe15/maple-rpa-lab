"""SQLite persistence: customers, loan applications, Loan Desk entries and the audit trail."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    legal_name TEXT NOT NULL,
    business_number TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    phone TEXT NOT NULL,
    credit_tier TEXT NOT NULL,
    years_in_business INTEGER NOT NULL,
    kyc_status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS applications (
    application_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    business_name TEXT NOT NULL,
    amount REAL NOT NULL,
    term_months INTEGER NOT NULL,
    annual_revenue REAL NOT NULL,
    purpose TEXT NOT NULL,
    source_file TEXT,
    payload_hash TEXT NOT NULL,
    risk_score INTEGER NOT NULL,
    status TEXT NOT NULL,
    decision_comment TEXT,
    decided_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS desk_entries (
    application_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    amount REAL NOT NULL,
    decision TEXT NOT NULL,
    risk_score INTEGER,
    notes TEXT,
    confirmation_number TEXT NOT NULL,
    entered_by TEXT NOT NULL,
    entered_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    role TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    application_id TEXT,
    outcome TEXT NOT NULL,
    detail TEXT
);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def seed_customers(self, seed_file: Path) -> int:
        customers = json.loads(Path(seed_file).read_text(encoding="utf-8"))
        with self.connect() as con:
            for c in customers:
                con.execute(
                    """INSERT OR IGNORE INTO customers VALUES
                    (:customer_id,:legal_name,:business_number,:contact_email,:phone,:credit_tier,:years_in_business,:kyc_status)""",
                    c,
                )
        return len(customers)

    def audit(self, role: str, actor: str, action: str, outcome: str,
              application_id: str | None = None, detail: str | None = None) -> None:
        with self.connect() as con:
            con.execute(
                "INSERT INTO audit (ts, role, actor, action, application_id, outcome, detail) VALUES (?,?,?,?,?,?,?)",
                (utcnow(), role, actor, action, application_id, outcome, detail),
            )
