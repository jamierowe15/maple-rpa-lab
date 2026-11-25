"""After the robots run, compare what actually happened with the answer key.

Reads the mock API's database (api/data/maple.db) and input/expected_outcomes.csv
and prints PASS/FAIL for every row:
  * Successful rows must exist in core banking with the expected route
    (PendingReview rows may already be Approved/Declined by a reviewer),
    the expected risk score, and a Loan Desk entry with a confirmation number.
  * Business-exception rows must NOT exist in core banking (the bot stopped them).
  * Skipped rows are informational (check the Dispatcher log / queue).

    python tools/verify_run.py            # uses api/data/maple.db
    python tools/verify_run.py --db path  # another database
"""
import argparse
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=ROOT / "api" / "data" / "maple.db")
    ap.add_argument("--key", type=Path, default=ROOT / "input" / "expected_outcomes.csv")
    a = ap.parse_args()
    if not a.db.exists():
        print(f"No database at {a.db}. Start the API and run the robots first.")
        return 2
    con = sqlite3.connect(a.db)
    con.row_factory = sqlite3.Row
    apps = {r["application_id"]: r for r in con.execute("SELECT * FROM applications")}
    desk = {r["application_id"]: r for r in con.execute("SELECT * FROM desk_entries")}

    passed = failed = 0
    for row in csv.DictReader(open(a.key, encoding="utf-8")):
        aid, status = row["ApplicationId"], row["ExpectedQueueStatus"]
        if row["DispatcherResult"].startswith("Skipped"):
            print(f"  INFO row {row['Row']:>2} {aid or '(blank)':<11} {row['DispatcherResult']}")
            continue
        problems = []
        if status == "Successful":
            app = apps.get(aid)
            if not app:
                problems.append("not found in core banking")
            else:
                ok_states = {row["ExpectedRoute"]}
                if row["ExpectedRoute"] == "PendingReview":
                    ok_states |= {"Approved", "Declined"}
                if app["status"] not in ok_states:
                    problems.append(f"status {app['status']} (expected {row['ExpectedRoute']})")
                if str(app["risk_score"]) != row["ExpectedRiskScore"]:
                    problems.append(f"risk {app['risk_score']} (expected {row['ExpectedRiskScore']})")
                d = desk.get(aid)
                if not d:
                    problems.append("no Loan Desk entry")
                elif d["decision"] != app["status"] and not (row["ExpectedRoute"] == "PendingReview" and d["decision"] == "PendingReview"):
                    problems.append(f"desk decision {d['decision']} != core {app['status']}")
        else:
            if aid in apps:
                problems.append("should have been stopped as a business exception but reached core banking")
        label = f"row {row['Row']:>2} {aid:<11} {row['ExpectedRoute'] or row['ExpectedReason']}"
        if problems:
            failed += 1
            print(f"  FAIL {label}: " + "; ".join(problems))
        else:
            passed += 1
            print(f"  PASS {label}")
    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
