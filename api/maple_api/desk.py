"""Maple Loan Desk - a deliberately old-fashioned web app with NO API.

This is the "legacy system of record" the robot must drive through the UI
(UI automation is the core of RPA). Every element the robot touches has a
stable id so selectors stay reliable. It can also misbehave on purpose:
sessions expire, and MAPLE_DESK_CHAOS_RATE makes pages show a system error.
"""
from __future__ import annotations

import hmac
import html
import random
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .db import Database, utcnow
from .settings import Settings

COOKIE = "desk_session"
DECISIONS = ["AutoApproved", "PendingReview", "Declined", "Approved"]

STYLE = """
body{font-family:Tahoma,Verdana,sans-serif;background:#e9edf2;margin:0;font-size:13px}
.top{background:#1f3864;color:#fff;padding:10px 16px;font-size:16px;font-weight:bold}
.top a{color:#cfe0ff;font-size:12px;float:right;margin-left:12px}
.box{background:#fff;border:1px solid #9aa8bb;margin:24px auto;padding:18px 22px;width:520px}
label{display:inline-block;width:150px;margin:6px 0}
input,select,textarea{width:300px;padding:3px;border:1px solid #7f8fa6;font-size:13px}
button{background:#2e5597;color:#fff;border:0;padding:6px 18px;margin-top:12px;cursor:pointer}
.err{background:#fde4e4;border:1px solid #c0392b;color:#7b241c;padding:8px;margin-bottom:10px}
.ok{background:#e5f5e5;border:1px solid #2e7d32;color:#1b5e20;padding:8px;margin-bottom:10px}
.note{background:#fff8e1;border:1px solid #f0b400;padding:8px;margin-bottom:10px}
.foot{color:#6b7a90;font-size:11px;text-align:center}
"""


def page(title: str, body: str, logged_in: bool = False) -> HTMLResponse:
    nav = ('<a id="lnkLogout" href="/desk/logout">Log out</a><a id="lnkHome" href="/desk/home">Home</a>'
           if logged_in else "")
    return HTMLResponse(f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Maple Loan Desk - {html.escape(title)}</title><style>{STYLE}</style></head>
<body><div class="top">Maple Loan Desk v3.2 {nav}</div><div class="box">{body}</div>
<p class="foot">Fictional system for the MapleLoan RPA lab. No real customer data.</p></body></html>""")


def system_error() -> HTMLResponse:
    return page("System Error", '<div class="err" id="systemError">Loan Desk is temporarily unavailable '
                '(error LD-500). Please try again later.</div>')


def build_desk_router(settings: Settings, db: Database, sessions: dict) -> APIRouter:
    r = APIRouter(prefix="/desk", include_in_schema=False)

    def current_user(request: Request) -> str | None:
        token = request.cookies.get(COOKIE)
        info = sessions.get(token) if token else None
        if not info:
            return None
        user, expires = info
        if datetime.now(timezone.utc) > expires:
            sessions.pop(token, None)
            return None
        return user

    def chaos() -> bool:
        return bool(settings.desk_chaos_rate) and random.random() < settings.desk_chaos_rate

    def login_page(message: str = "") -> HTMLResponse:
        msg = f'<div class="err" id="loginError">{html.escape(message)}</div>' if message else ""
        return page("Login", f"""{msg}<h2 id="loginHeader">Sign in</h2>
<form method="post" action="/desk/login">
<label for="username">User ID</label><input id="username" name="username" autocomplete="off"><br>
<label for="password">Password</label><input id="password" name="password" type="password"><br>
<button id="btnLogin" type="submit">Sign in</button></form>""")

    @r.get("", response_class=HTMLResponse)
    @r.get("/", response_class=HTMLResponse)
    @r.get("/login", response_class=HTMLResponse)
    def get_login():
        return login_page()

    @r.post("/login", response_class=HTMLResponse)
    def post_login(username: str = Form(""), password: str = Form("")):
        ok = hmac.compare_digest(username.encode(), settings.desk_user.encode()) and \
            hmac.compare_digest(password.encode(), settings.desk_password.encode())
        db.audit("desk", username[:64] or "anonymous", "desk:login", "OK" if ok else "DENIED")
        if not ok:
            return login_page("Invalid user ID or password.")
        token = secrets.token_urlsafe(24)
        sessions[token] = (username, datetime.now(timezone.utc) + timedelta(minutes=settings.desk_session_minutes))
        resp = RedirectResponse("/desk/home", status_code=303)
        resp.set_cookie(COOKIE, token, httponly=True, samesite="strict")
        return resp

    @r.get("/logout")
    def logout(request: Request):
        sessions.pop(request.cookies.get(COOKIE, ""), None)
        resp = RedirectResponse("/desk/login", status_code=303)
        resp.delete_cookie(COOKIE)
        return resp

    @r.get("/home", response_class=HTMLResponse)
    def home(request: Request):
        user = current_user(request)
        if not user:
            return RedirectResponse("/desk/login", status_code=303)
        if chaos():
            return system_error()
        with db.connect() as con:
            n = con.execute("SELECT COUNT(*) FROM desk_entries").fetchone()[0]
        return page("Home", f"""<h2 id="homeHeader">Welcome, {html.escape(user)}</h2>
<p>Records on file: <span id="recordCount">{n}</span></p>
<p><a id="lnkNewEntry" href="/desk/entry">New loan decision entry</a></p>""", logged_in=True)

    @r.get("/entry", response_class=HTMLResponse)
    def entry_form(request: Request):
        if not current_user(request):
            return RedirectResponse("/desk/login", status_code=303)
        if chaos():
            return system_error()
        options = "".join(f'<option value="{d}">{d}</option>' for d in DECISIONS)
        return page("Loan Entry", f"""<h2 id="entryHeader">Loan decision entry</h2>
<form method="post" action="/desk/entry" onsubmit="return validateEntry()">
<div class="err" id="clientError" style="display:none"></div>
<label for="txtApplicationId">Application ID</label><input id="txtApplicationId" name="application_id"><br>
<label for="txtCustomerId">Customer ID</label><input id="txtCustomerId" name="customer_id"><br>
<label for="txtAmount">Amount (CAD)</label><input id="txtAmount" name="amount"><br>
<label for="ddlDecision">Decision</label><select id="ddlDecision" name="decision">{options}</select><br>
<label for="txtRiskScore">Risk score</label><input id="txtRiskScore" name="risk_score"><br>
<label for="txtNotes">Notes</label><textarea id="txtNotes" name="notes" rows="3"></textarea><br>
<button id="btnSave" type="submit">Save</button></form>
<script>
// Client-side validation, like many legacy line-of-business apps.
function validateEntry() {{
  var errs = [];
  var id = document.getElementById('txtApplicationId').value.trim();
  var amt = document.getElementById('txtAmount').value.replace(/[$,]/g, '').trim();
  if (!/^MPL-\\d{{6}}$/.test(id)) errs.push('Application ID must look like MPL-123456.');
  if (isNaN(parseFloat(amt)) || parseFloat(amt) <= 0) errs.push('Amount must be a positive number.');
  var box = document.getElementById('clientError');
  if (errs.length) {{ box.innerText = errs.join(' '); box.style.display = 'block'; return false; }}
  return true;
}}
</script>""", logged_in=True)

    @r.post("/entry", response_class=HTMLResponse)
    def save_entry(request: Request, application_id: str = Form(""), customer_id: str = Form(""),
                   amount: str = Form(""), decision: str = Form(""), risk_score: str = Form(""),
                   notes: str = Form("")):
        user = current_user(request)
        if not user:
            return RedirectResponse("/desk/login", status_code=303)
        if chaos():
            return system_error()
        application_id = application_id.strip()
        try:
            amt = float(re.sub(r"[$,\s]", "", amount))
        except ValueError:
            amt = -1
        errors = []
        if not re.match(r"^MPL-\d{6}$", application_id):
            errors.append("Application ID is invalid.")
        if not re.match(r"^C\d{5}$", customer_id.strip()):
            errors.append("Customer ID is invalid.")
        if amt <= 0:
            errors.append("Amount is invalid.")
        if decision not in DECISIONS:
            errors.append("Decision is invalid.")
        if errors:
            return page("Loan Entry", f'<div class="err" id="errorMessage">{html.escape(" ".join(errors))}</div>'
                        '<a id="lnkBack" href="/desk/entry">Back</a>', logged_in=True)
        rs = int(risk_score) if risk_score.strip().isdigit() else None
        with db.connect() as con:
            existing = con.execute("SELECT * FROM desk_entries WHERE application_id=?", (application_id,)).fetchone()
            if existing and existing["decision"] == decision:
                conf = existing["confirmation_number"]
                notice = (f'<div class="note" id="noticeMessage">Application {html.escape(application_id)} is already '
                          f'recorded with this decision. Existing confirmation shown.</div>')
            else:
                conf = "LD-" + "".join(random.choice("0123456789") for _ in range(6))
                notice = ""
                con.execute("INSERT OR REPLACE INTO desk_entries VALUES (?,?,?,?,?,?,?,?,?)",
                            (application_id, customer_id.strip(), amt, decision, rs, notes[:500], conf, user, utcnow()))
        db.audit("desk", user, "desk:entry", "OK", application_id, f"{decision} {conf}")
        return page("Saved", f"""{notice}<div class="ok" id="successMessage">Decision saved.</div>
<p>Confirmation #: <span id="confirmationNumber">{conf}</span></p>
<p><a id="lnkAnother" href="/desk/entry">Enter another</a></p>""", logged_in=True)

    return r
