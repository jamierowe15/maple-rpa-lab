"""Python REFERENCE implementation of the MapleLoan Dispatcher + Performer logic.

This is NOT the robot. It is the executable specification your UiPath robots
must match: same checks, same order, same API calls, same outcomes. CI runs it
against the mock API and then runs verify_run.py, which proves the answer key,
the API and the rules all agree. If your UiPath run disagrees with this script,
the bug is in your workflow.

    python tools/reference_bot.py --base-url http://127.0.0.1:8000 --bot-key <key> \
        --desk-user maplebot --desk-password <pwd> [--db api/data/maple.db]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import httpx
from openpyxl import load_workbook
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
REVIEW_AMOUNT, RISK_REVIEW, RISK_DECLINE = 250_000, 60, 85


class BusinessRuleException(Exception):
    pass


class SystemException(Exception):
    pass


def validate(item: dict) -> list[str]:
    errs = []
    clean = lambda v: str(v if v is not None else "").replace("$", "").replace(",", "").strip()
    if not re.match(r"^MPL-\d{6}$", item["ApplicationId"]):
        errs.append("application ID format")
    if not re.match(r"^C\d{5}$", item["CustomerId"] or ""):
        errs.append("customer ID format")
    amt = clean(item["RequestedAmount"])
    if not amt:
        errs.append("amount missing")
    else:
        try:
            if not 5000 <= float(amt) <= 2_000_000:
                errs.append("amount out of range")
        except ValueError:
            errs.append("amount not a number")
    try:
        term = float(clean(item["TermMonths"]))
        if term != int(term):
            errs.append("term not a whole number")
        elif not 6 <= term <= 120:
            errs.append("term out of range")
    except ValueError:
        errs.append("term not a whole number")
    try:
        if float(clean(item["AnnualRevenue"])) <= 0:
            raise ValueError
    except ValueError:
        errs.append("annual revenue missing or not positive")
    return errs


def pdf_fields(path: Path) -> dict:
    text = "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
    def f(label):
        m = re.search(re.escape(label) + r":[ \t]*\r?\n?[ \t]*([^\r\n]+)", text, re.I)
        return m.group(1).strip() if m else ""
    return {"ApplicationId": f("Application ID"), "CustomerId": f("Customer ID"),
            "Amount": f("Requested Amount").replace("$", "").replace(",", "")}


def dispatcher(manifest: Path) -> list[dict]:
    ws = load_workbook(manifest, data_only=True)["Applications"]
    rows = list(ws.iter_rows(values_only=True))
    header, queue, refs = rows[0], [], set()
    for r in rows[1:]:
        item = dict(zip(header, r))
        ref = (item["ApplicationId"] or "").strip()
        if not ref:
            print("  dispatcher: skipped row with no ApplicationId")
            continue
        if ref in refs:   # Orchestrator rejects duplicate references when "Enforce unique references" is on
            print(f"  dispatcher: skipped duplicate reference {ref}")
            continue
        refs.add(ref)
        item["ApplicationId"] = ref
        queue.append(item)
    return queue


def call(client, method, path, **kw):
    try:
        r = client.request(method, path, **kw)
    except httpx.HTTPError as e:
        raise SystemException(f"Maple API unreachable: {e}")
    if r.status_code >= 500:
        raise SystemException(f"Maple API {r.status_code}")
    if r.status_code in (401, 403):
        raise SystemException(f"Maple API auth failure {r.status_code} - check the credential asset")
    return r


def performer_item(item, api, desk, docs: Path):
    aid = item["ApplicationId"]
    errs = validate(item)
    if errs:
        raise BusinessRuleException("Validation failed: " + "; ".join(errs))
    pdf = docs / item["DocumentFile"]
    if not pdf.exists():
        raise BusinessRuleException(f"Application document not found: {item['DocumentFile']}")
    f = pdf_fields(pdf)
    if f["ApplicationId"] != aid or f["CustomerId"] != item["CustomerId"] or \
            abs(float(f["Amount"] or 0) - float(item["RequestedAmount"])) > 0.005:
        raise BusinessRuleException("PDF does not match manifest")
    r = call(api, "GET", f"/api/v1/customers/{item['CustomerId']}")
    if r.status_code == 404:
        raise BusinessRuleException("Customer not found")
    cust = r.json()
    if cust["kyc_status"] != "Verified":
        raise BusinessRuleException(f"Customer KYC is {cust['kyc_status']}")
    body = {"application_id": aid, "customer_id": item["CustomerId"], "business_name": item["BusinessName"],
            "amount": float(item["RequestedAmount"]), "term_months": int(item["TermMonths"]),
            "annual_revenue": float(item["AnnualRevenue"]), "purpose": item["Purpose"], "source_file": item["DocumentFile"]}
    r = call(api, "POST", "/api/v1/loan-applications", json=body)
    if r.status_code in (404, 409, 422):
        raise BusinessRuleException(f"Core banking rejected: {r.json()['detail']}")
    risk = r.json()["risk_score"]
    amount = body["amount"]
    route = "Declined" if risk >= RISK_DECLINE else "PendingReview" if (amount > REVIEW_AMOUNT or risk >= RISK_REVIEW) else "AutoApproved"
    r = call(api, "PATCH", f"/api/v1/loan-applications/{aid}/decision", json={"decision": route, "comment": "robot"})
    if r.status_code >= 400:
        raise BusinessRuleException(f"Decision rejected: {r.text}")
    page = desk.post("/desk/entry", data={"application_id": aid, "customer_id": item["CustomerId"],
                                          "amount": f"{amount:.2f}", "decision": route, "risk_score": str(risk),
                                          "notes": "MapleLoan.Performer"}).text
    if 'id="systemError"' in page or 'id="btnLogin"' in page:
        raise SystemException("Loan Desk unavailable or session expired")
    conf = re.search(r'id="confirmationNumber">(LD-\d{6})', page)
    if not conf:
        raise SystemException("No confirmation number on Loan Desk")
    return route, risk, conf.group(1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--bot-key", required=True)
    ap.add_argument("--desk-user", default="maplebot")
    ap.add_argument("--desk-password", required=True)
    ap.add_argument("--manifest", type=Path, default=ROOT / "input" / "Daily_Loan_Manifest.xlsx")
    a = ap.parse_args()
    headers = {"X-API-Key": a.bot_key, "X-Actor": "reference_bot"}
    api = httpx.Client(base_url=a.base_url, headers=headers, timeout=20)
    desk = httpx.Client(base_url=a.base_url, timeout=20, follow_redirects=True)
    desk.post("/desk/login", data={"username": a.desk_user, "password": a.desk_password})

    counts = {"Successful": 0, "Business": 0, "System": 0}
    for item in dispatcher(a.manifest):
        try:
            route, risk, conf = performer_item(item, api, desk, a.manifest.parent / "documents")
            counts["Successful"] += 1
            print(f"  OK   {item['ApplicationId']:<11} {route:<13} risk={risk:<3} {conf}")
        except BusinessRuleException as e:
            counts["Business"] += 1
            print(f"  BRE  {item['ApplicationId']:<11} {e}")
        except SystemException as e:
            counts["System"] += 1
            print(f"  SYS  {item['ApplicationId']:<11} {e}")
    print(json.dumps(counts))
    return 0 if counts["System"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
