# Process Definition Document: Small-Business Loan Intake (as-is → to-be)

## As-is (manual)
1. Every morning the loans team downloads the branch manifest (Excel) and the PDF applications.
2. For each row: open the PDF, check it against the manifest, look up the customer in core banking, check KYC.
3. Key the application into core banking, read the risk score, and decide the route using the credit policy thresholds.
4. Key the decision into the Maple Loan Desk and note the confirmation number.
5. Email high-value and high-risk applications to a credit reviewer, wait, then update both systems.
6. At 5 p.m., build a summary spreadsheet for the manager.

**Pain points:** about 6 minutes per application, keying errors, no consistent audit trail, review emails get lost, and the daily summary is late.

## To-be (automated)
| Step | Actor |
|---|---|
| Queue each manifest row (07:00) | Dispatcher robot |
| Validate, check the PDF, look up the customer, POST, route, record in the Loan Desk | Performer robot |
| Summarise flagged loans | AI agent |
| Approve / decline flagged loans | Credit reviewer (Action Center) |
| Apply the reviewer's decision to both systems | ReviewOrchestrator robot |
| Daily summary (17:00) | Reporter robot |
| Ad-hoc status lookups | Branch staff via Assistant (attended) |
| Fix business exceptions | Loans team, from the queue's Failed (Business) list |

## Business rules
See SDD §3. Credit thresholds are owned by Credit Risk and changed via Orchestrator assets (change ticket required).

## Exceptions the business handles
Validation errors, missing/mismatched documents, unknown customers, KYC not verified. Each one appears in the queue with a plain-English reason.

## Success measures
Straight-through rate (AutoApproved + Declined without a human), average handling time, business-exception rate by branch, review turnaround.
