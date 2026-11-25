"""Generate the MapleLoan lab's input: a daily manifest (Excel), one PDF loan
application per row, and an answer key (expected_outcomes.csv) that tells you
exactly what the robots should do with every row.

All names, numbers and documents are FICTIONAL.

Usage:
    python tools/testdata/generate_test_data.py                 # IDs MPL-260001...
    python tools/testdata/generate_test_data.py --start 270001  # fresh IDs for a re-run
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api"))
from maple_api.risk import risk_score  # noqa: E402  (same rule the API uses)

# Must match the Orchestrator assets / Config.xlsx values used in the lab
REVIEW_THRESHOLD = 250_000      # asset MapleLoan_ReviewAmountThreshold
RISK_REVIEW_THRESHOLD = 60      # asset MapleLoan_RiskReviewThreshold
DECLINE_THRESHOLD = 85          # asset MapleLoan_RiskDeclineThreshold

CUSTOMERS = {c["customer_id"]: c for c in json.loads(
    (ROOT / "api" / "maple_api" / "data" / "seed_customers.json").read_text(encoding="utf-8"))}

# n, customer, amount, term, revenue, purpose, special
ROWS = [
    (1, "C10001", 120000, 60, 480000, "Commercial ovens", None),
    (2, "C10002", 80000, 48, 300000, "Diagnostic equipment", None),
    (3, "C10003", 400000, 84, 2000000, "Second clinic fit-out", None),
    (4, "C10004", 90000, 60, 150000, "Roasting machine", None),
    (5, "C10005", 45000, 36, 600000, "Wide-format printer", None),
    (6, "C10006", 150000, 72, 260000, "Refrigeration upgrade", None),
    (7, "C10007", 60000, 60, 90000, "Studio expansion", None),
    (8, "C10008", 750000, 120, 5000000, "Fleet of delivery vans", None),
    (9, "C10009", 50000, 48, 40000, "Storefront renovation", None),
    (10, "C10010", 30000, 24, 200000, "Working capital", None),
    (11, "C10011", 200000, 60, 700000, "Warehouse racking", None),
    (12, "C10012", 175000, 60, 900000, "Dispensary automation", None),
    (13, "C10013", 50000, 36, 400000, "CNC router", "kyc_expired"),
    (14, "C10014", 70000, 48, 350000, "Canning line", "kyc_pending"),
    (15, "C19999", 40000, 36, 250000, "Equipment", "unknown_customer"),
    (16, "C10015", None, 60, 800000, "Playground equipment", "blank_amount"),
    (17, "C10001", -5000, 24, 480000, "Delivery bike", "negative_amount"),
    (18, "C10002", 25000, 24, 300000, "Tools", "bad_app_id"),
    (19, "C10005", 60000, 200, 600000, "Building purchase", "bad_term"),
    (20, "C10006", 40000, 36, 260000, "POS terminals", "missing_pdf"),
    (21, "C10011", 95000, 60, 700000, "Showroom displays", "pdf_mismatch"),
    (22, None, None, None, None, None, "duplicate_of_2"),
    (23, None, None, None, None, None, "blank_id"),
    (24, "C10015", 220000, 60, 1100000, "Building retrofit", None),
    (25, "C10002", 260000, 60, 1000000, "Second location", None),
]


def route(amount: float, risk: int) -> str:
    if risk >= DECLINE_THRESHOLD:
        return "Declined"
    if amount > REVIEW_THRESHOLD or risk >= RISK_REVIEW_THRESHOLD:
        return "PendingReview"
    return "AutoApproved"


def write_pdf(path: Path, fields: list[tuple[str, str]]) -> None:
    c = canvas.Canvas(str(path), pagesize=LETTER)
    w, h = LETTER
    c.setFillColorRGB(0.12, 0.22, 0.39)
    c.rect(0, h - 70, w, 70, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, h - 45, "Maple Bank - Small Business Loan Application")
    c.setFillColorRGB(0.75, 0.1, 0.1)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, h - 90, "FICTIONAL TEST DATA - MapleLoan RPA lab - not a real bank or customer")
    c.setFillColorRGB(0, 0, 0)
    y = h - 130
    for label, value in fields:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(40, y, f"{label}:")
        c.setFont("Helvetica", 11)
        c.drawString(210, y, value)
        y -= 24
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(40, y - 30, "Applicant signature: ______________________     Date: " + date.today().isoformat())
    c.showPage()
    c.save()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=260001, help="first application number")
    ap.add_argument("--out", type=Path, default=ROOT / "input")
    args = ap.parse_args()

    out: Path = args.out
    docs = out / "documents"
    if docs.exists():
        shutil.rmtree(docs)
    docs.mkdir(parents=True)

    def app_id(n: int) -> str:
        return f"MPL-{args.start + n - 1:06d}"

    wb = Workbook()
    ws = wb.active
    ws.title = "Applications"
    header = ["ApplicationId", "CustomerId", "BusinessName", "RequestedAmount", "TermMonths",
              "AnnualRevenue", "Purpose", "DocumentFile", "BranchTransit", "SubmittedBy"]
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3864")

    key_rows = []
    first_two = None
    for n, cust, amount, term, revenue, purpose, special in ROWS:
        if special == "duplicate_of_2":
            ws.append(first_two)
            key_rows.append([n, first_two[0], "Skipped - duplicate reference", "", "", "", ""])
            continue
        if special == "blank_id":
            ws.append(["", "C10003", "Harbourfront Dental Group", 10000, 12, 2000000, "Chairs", "", "00412", "branch-0412"])
            key_rows.append([n, "", "Skipped - no ApplicationId", "", "", "", ""])
            continue

        aid = f"MPL-{str(args.start)[:2]}A{n:03d}" if special == "bad_app_id" else app_id(n)  # deliberately invalid, unique per batch
        c = CUSTOMERS.get(cust, {"legal_name": "Unregistered Holdings Co.", "business_number": "899999999",
                                 "contact_email": "info@unregistered.example", "phone": "416-555-0199",
                                 "credit_tier": "D", "years_in_business": 0})
        doc_name = f"{aid}.pdf"
        row = [aid, cust, c["legal_name"], amount, term, revenue, purpose, doc_name,
               f"00{400 + n}", f"branch-{400 + n:04d}"]
        ws.append(row)
        if n == 2:
            first_two = row

        if special != "missing_pdf":
            pdf_amount = 59000 if special == "pdf_mismatch" else amount
            write_pdf(docs / doc_name, [
                ("Application ID", aid),
                ("Customer ID", cust),
                ("Legal Business Name", c["legal_name"]),
                ("Business Number", c["business_number"]),
                ("Contact Email", c["contact_email"]),
                ("Phone", c["phone"]),
                ("Requested Amount", f"${pdf_amount:,.2f}" if isinstance(pdf_amount, (int, float)) else ""),
                ("Term (months)", str(term)),
                ("Annual Revenue", f"${revenue:,.2f}"),
                ("Purpose", purpose),
            ])

        reasons = {
            "kyc_expired": "Business exception - customer KYC is Expired",
            "kyc_pending": "Business exception - customer KYC is Pending",
            "unknown_customer": "Business exception - customer not found",
            "blank_amount": "Business exception - validation: amount missing",
            "negative_amount": "Business exception - validation: amount out of range",
            "bad_app_id": "Business exception - validation: application ID format",
            "bad_term": "Business exception - validation: term out of range",
            "missing_pdf": "Business exception - application document not found",
            "pdf_mismatch": "Business exception - PDF amount does not match manifest",
        }
        if special:
            key_rows.append([n, aid, "Queued", "Failed (Business)", "", reasons[special], ""])
        else:
            risk = risk_score(amount, revenue, term, c["credit_tier"], c["years_in_business"])
            key_rows.append([n, aid, "Queued", "Successful", route(amount, risk), "", risk])

    for col, width in zip("ABCDEFGHIJ", [14, 11, 32, 16, 11, 15, 26, 18, 13, 14]):
        ws.column_dimensions[col].width = width
    manifest = out / "Daily_Loan_Manifest.xlsx"
    wb.save(manifest)

    with open(out / "expected_outcomes.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["Row", "ApplicationId", "DispatcherResult", "ExpectedQueueStatus",
                     "ExpectedRoute", "ExpectedReason", "ExpectedRiskScore"])
        wr.writerows(key_rows)

    pdfs = len(list(docs.glob("*.pdf")))
    print(f"Wrote {manifest} ({len(ROWS)} rows), {pdfs} PDFs in {docs}, and expected_outcomes.csv")


if __name__ == "__main__":
    main()
