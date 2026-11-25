"""Maple Core Banking - mock REST API for the MapleLoan RPA lab.

Fictional bank, fictional data. Run locally:
    python -m uvicorn maple_api.main:app --host 127.0.0.1 --port 8000

Every /api/v1 call needs an X-API-Key header. Keys map to roles (bot, reviewer,
auditor, admin) and roles map to permissions (see settings.ROLE_PERMISSIONS).
Every call is written to the audit table.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from .db import Database, utcnow
from .desk import build_desk_router
from .risk import risk_score
from .settings import Settings, load_settings

HERE = Path(__file__).resolve().parent
APP_ID_RE = re.compile(r"^MPL-\d{6}$")
CUST_ID_RE = re.compile(r"^C\d{5}$")


# ----------------------------------------------------------------- models
class ApplicationIn(BaseModel):
    application_id: str
    customer_id: str
    business_name: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0, le=5_000_000)
    term_months: int = Field(ge=1, le=360)
    annual_revenue: float = Field(ge=0)
    purpose: str = Field(min_length=1, max_length=200)
    source_file: Optional[str] = Field(default=None, max_length=260)

    @field_validator("application_id")
    @classmethod
    def _app_id(cls, v: str) -> str:
        if not APP_ID_RE.match(v):
            raise ValueError("application_id must look like MPL-123456")
        return v

    @field_validator("customer_id")
    @classmethod
    def _cust_id(cls, v: str) -> str:
        if not CUST_ID_RE.match(v):
            raise ValueError("customer_id must look like C12345")
        return v


BotDecision = Literal["AutoApproved", "PendingReview", "Declined"]
ReviewerDecision = Literal["Approved", "Declined"]


class DecisionIn(BaseModel):
    decision: Literal["AutoApproved", "PendingReview", "Declined", "Approved"]
    comment: str = Field(default="", max_length=500)


class ChaosIn(BaseModel):
    api_rate: Optional[float] = Field(default=None, ge=0, le=1)
    desk_rate: Optional[float] = Field(default=None, ge=0, le=1)
    latency_ms: Optional[int] = Field(default=None, ge=0, le=60_000)


@dataclass
class Principal:
    role: str
    actor: str


# ----------------------------------------------------------------- helpers
def mask_business_number(bn: str) -> str:
    return "*" * max(0, len(bn) - 3) + bn[-3:]


def payload_hash(app_in: ApplicationIn) -> str:
    data = app_in.model_dump()
    data.pop("source_file", None)
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def row_to_app(row) -> dict:
    d = dict(row)
    d.pop("payload_hash", None)
    return d


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    db = Database(settings.db_path)
    db.seed_customers(HERE / "data" / "seed_customers.json")

    app = FastAPI(title="Maple Core Banking (mock)", version="1.0.0",
                  description="Fictional core-banking API used by the MapleLoan UiPath lab.")
    app.state.settings = settings
    app.state.db = db
    app.state.sessions = {}

    # ------------------------------------------------- chaos middleware
    @app.middleware("http")
    async def chaos(request: Request, call_next):
        s: Settings = request.app.state.settings
        if request.url.path.startswith("/api/v1"):
            if s.chaos_latency_ms:
                await asyncio.sleep(s.chaos_latency_ms / 1000)
            if s.chaos_rate and random.random() < s.chaos_rate:
                return JSONResponse(status_code=503, content={
                    "code": "SERVICE_UNAVAILABLE",
                    "detail": "Maple Core Banking is temporarily unavailable. Retry later."})
        return await call_next(request)

    # ------------------------------------------------- auth
    def principal(x_api_key: Optional[str] = Header(default=None),
                  x_actor: Optional[str] = Header(default=None)) -> Principal:
        if not x_api_key:
            raise HTTPException(401, detail={"code": "MISSING_API_KEY", "detail": "X-API-Key header is required"})
        for role, key in settings.api_keys.items():
            if hmac.compare_digest(x_api_key.encode(), key.encode()):
                return Principal(role=role, actor=(x_actor or role)[:64])
        db.audit("unknown", (x_actor or "unknown")[:64], "auth", "DENIED", detail="invalid api key")
        raise HTTPException(401, detail={"code": "INVALID_API_KEY", "detail": "API key not recognised"})

    def require(permission: str):
        def checker(p: Principal = Depends(principal)) -> Principal:
            if permission not in settings.roles.get(p.role, set()):
                db.audit(p.role, p.actor, permission, "DENIED")
                raise HTTPException(403, detail={"code": "FORBIDDEN",
                                                 "detail": f"role '{p.role}' lacks permission '{permission}'"})
            return p
        return checker

    # ------------------------------------------------- routes
    @app.get("/health")
    def health():
        return {"status": "ok", "time": utcnow(), "chaos": {
            "api_rate": settings.chaos_rate, "desk_rate": settings.desk_chaos_rate,
            "latency_ms": settings.chaos_latency_ms}}

    @app.get("/api/v1/customers/{customer_id}")
    def get_customer(customer_id: str, p: Principal = Depends(require("customers:read"))):
        with db.connect() as con:
            row = con.execute("SELECT * FROM customers WHERE customer_id=?", (customer_id,)).fetchone()
        if not row:
            db.audit(p.role, p.actor, "customers:read", "NOT_FOUND", detail=customer_id)
            raise HTTPException(404, detail={"code": "CUSTOMER_NOT_FOUND", "detail": f"No customer {customer_id}"})
        c = dict(row)
        if p.role != "reviewer":  # data minimisation: only reviewers see the full business number
            c["business_number"] = mask_business_number(c["business_number"])
            c["contact_email"] = re.sub(r"^[^@]+", "****", c["contact_email"])
            c["phone"] = "***-***-" + c["phone"][-4:]
        db.audit(p.role, p.actor, "customers:read", "OK", detail=customer_id)
        return c

    @app.post("/api/v1/loan-applications", status_code=201)
    def create_application(body: ApplicationIn, p: Principal = Depends(require("applications:create"))):
        h = payload_hash(body)
        with db.connect() as con:
            cust = con.execute("SELECT * FROM customers WHERE customer_id=?", (body.customer_id,)).fetchone()
            if not cust:
                db.audit(p.role, p.actor, "applications:create", "REJECTED", body.application_id, "customer not found")
                raise HTTPException(404, detail={"code": "CUSTOMER_NOT_FOUND", "detail": f"No customer {body.customer_id}"})
            if cust["kyc_status"] != "Verified":
                db.audit(p.role, p.actor, "applications:create", "REJECTED", body.application_id, "kyc not verified")
                raise HTTPException(422, detail={"code": "KYC_NOT_VERIFIED",
                                                 "detail": f"Customer KYC status is {cust['kyc_status']}"})
            existing = con.execute("SELECT * FROM applications WHERE application_id=?", (body.application_id,)).fetchone()
            if existing:
                if existing["payload_hash"] == h:
                    # Idempotent replay: same application re-sent (e.g. after a robot retry).
                    db.audit(p.role, p.actor, "applications:create", "REPLAYED", body.application_id)
                    return JSONResponse(status_code=200, content={**row_to_app(existing), "replayed": True})
                db.audit(p.role, p.actor, "applications:create", "CONFLICT", body.application_id)
                raise HTTPException(409, detail={"code": "DUPLICATE_APPLICATION",
                                                 "detail": "Application ID already exists with different data",
                                                 "existing_status": existing["status"]})
            score = risk_score(body.amount, body.annual_revenue, body.term_months,
                               cust["credit_tier"], cust["years_in_business"])
            now = utcnow()
            con.execute(
                """INSERT INTO applications (application_id, customer_id, business_name, amount, term_months,
                annual_revenue, purpose, source_file, payload_hash, risk_score, status, decision_comment,
                decided_by, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (body.application_id, body.customer_id, body.business_name, body.amount, body.term_months,
                 body.annual_revenue, body.purpose, body.source_file, h, score, "Submitted", None, None, now, now))
            row = con.execute("SELECT * FROM applications WHERE application_id=?", (body.application_id,)).fetchone()
        db.audit(p.role, p.actor, "applications:create", "CREATED", body.application_id, f"risk={score}")
        return {**row_to_app(row), "replayed": False}

    @app.get("/api/v1/loan-applications/{application_id}")
    def get_application(application_id: str, p: Principal = Depends(require("applications:read"))):
        with db.connect() as con:
            row = con.execute("SELECT * FROM applications WHERE application_id=?", (application_id,)).fetchone()
        if not row:
            db.audit(p.role, p.actor, "applications:read", "NOT_FOUND", application_id)
            raise HTTPException(404, detail={"code": "APPLICATION_NOT_FOUND", "detail": f"No application {application_id}"})
        db.audit(p.role, p.actor, "applications:read", "OK", application_id)
        return row_to_app(row)

    @app.get("/api/v1/loan-applications")
    def list_applications(status: Optional[str] = None, limit: int = Query(100, ge=1, le=1000),
                          p: Principal = Depends(require("applications:read"))):
        sql, args = "SELECT * FROM applications", []
        if status:
            sql, args = sql + " WHERE status=?", [status]
        sql += " ORDER BY created_at DESC LIMIT ?"
        with db.connect() as con:
            rows = con.execute(sql, (*args, limit)).fetchall()
        db.audit(p.role, p.actor, "applications:list", "OK", detail=f"status={status}")
        return [row_to_app(r) for r in rows]

    @app.patch("/api/v1/loan-applications/{application_id}/decision")
    def decide(application_id: str, body: DecisionIn, p: Principal = Depends(principal)):
        perms = settings.roles.get(p.role, set())
        with db.connect() as con:
            row = con.execute("SELECT * FROM applications WHERE application_id=?", (application_id,)).fetchone()
            if not row:
                raise HTTPException(404, detail={"code": "APPLICATION_NOT_FOUND", "detail": f"No application {application_id}"})
            current = row["status"]
            if current == body.decision:
                db.audit(p.role, p.actor, "applications:decision", "UNCHANGED", application_id, body.decision)
                return {**row_to_app(row), "unchanged": True}
            if current == "Submitted" and body.decision in ("AutoApproved", "PendingReview", "Declined"):
                needed = "applications:route"
            elif current == "PendingReview" and body.decision in ("Approved", "Declined"):
                needed = "applications:decide"
            else:
                db.audit(p.role, p.actor, "applications:decision", "INVALID_TRANSITION", application_id,
                         f"{current}->{body.decision}")
                raise HTTPException(409, detail={"code": "INVALID_TRANSITION",
                                                 "detail": f"Cannot move from {current} to {body.decision}"})
            if needed not in perms:
                db.audit(p.role, p.actor, "applications:decision", "DENIED", application_id, f"{current}->{body.decision}")
                raise HTTPException(403, detail={"code": "FORBIDDEN",
                                                 "detail": f"role '{p.role}' cannot set {body.decision} on a {current} application"})
            con.execute("UPDATE applications SET status=?, decision_comment=?, decided_by=?, updated_at=? WHERE application_id=?",
                        (body.decision, body.comment, f"{p.role}:{p.actor}", utcnow(), application_id))
            row = con.execute("SELECT * FROM applications WHERE application_id=?", (application_id,)).fetchone()
        db.audit(p.role, p.actor, "applications:decision", "OK", application_id, f"{current}->{body.decision}")
        return {**row_to_app(row), "unchanged": False}

    @app.get("/api/v1/reports/daily")
    def daily_report(date: Optional[str] = None, p: Principal = Depends(require("reports:read"))):
        day = date or utcnow()[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
            raise HTTPException(422, detail={"code": "BAD_DATE", "detail": "date must be YYYY-MM-DD"})
        with db.connect() as con:
            rows = con.execute("SELECT status, COUNT(*) n, COALESCE(SUM(amount),0) total, COALESCE(AVG(risk_score),0) avg_risk "
                               "FROM applications WHERE substr(created_at,1,10)=? GROUP BY status", (day,)).fetchall()
            desk = con.execute("SELECT COUNT(*) FROM desk_entries WHERE substr(entered_at,1,10)=?", (day,)).fetchone()[0]
        by_status = {r["status"]: r["n"] for r in rows}
        total = sum(by_status.values())
        db.audit(p.role, p.actor, "reports:daily", "OK", detail=day)
        return {"date": day, "total_applications": total, "by_status": by_status,
                "total_amount": round(sum(r["total"] for r in rows), 2),
                "average_risk": round(sum(r["avg_risk"] * r["n"] for r in rows) / total, 1) if total else 0,
                "desk_entries": desk}

    @app.get("/api/v1/audit")
    def audit_log(limit: int = Query(50, ge=1, le=1000), application_id: Optional[str] = None,
                  p: Principal = Depends(require("audit:read"))):
        sql, args = "SELECT * FROM audit", []
        if application_id:
            sql, args = sql + " WHERE application_id=?", [application_id]
        with db.connect() as con:
            rows = con.execute(sql + " ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()
        return [dict(r) for r in rows]

    @app.get("/admin/chaos")
    def get_chaos(p: Principal = Depends(require("admin:chaos"))):
        return {"api_rate": settings.chaos_rate, "desk_rate": settings.desk_chaos_rate, "latency_ms": settings.chaos_latency_ms}

    @app.post("/admin/chaos")
    def set_chaos(body: ChaosIn, p: Principal = Depends(require("admin:chaos"))):
        if body.api_rate is not None:
            settings.chaos_rate = body.api_rate
        if body.desk_rate is not None:
            settings.desk_chaos_rate = body.desk_rate
        if body.latency_ms is not None:
            settings.chaos_latency_ms = body.latency_ms
        db.audit(p.role, p.actor, "admin:chaos", "OK", detail=body.model_dump_json())
        return get_chaos(p)

    @app.get("/dashboard", include_in_schema=False)
    def dashboard():
        return FileResponse(HERE / "static" / "dashboard.html")

    app.include_router(build_desk_router(settings, db, app.state.sessions))
    return app


app = create_app()
