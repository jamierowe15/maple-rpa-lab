# Runbook: MapleLoan Production Support

## Daily checks (08:00 and 17:30 ET)
1. Orchestrator → MapleLoan → **Jobs**: the Dispatcher ran at 07:00 and the Performers are Successful. Nothing is Faulted or stuck Pending/Running for more than 30 min.
2. **Queues → MapleLoan_Intake**: New = 0 by about 09:00; check Failed (Application) = 0 and Abandoned = 0.
3. **MapleLoan_Review**: tasks are being worked in Action Center (Suspended jobs = open tasks).
4. The Reporter files exist in the reports folder.
5. Dashboard: no unexpected `DENIED` outcomes in the audit trail.

## Common alerts and actions

| Alert / symptom | Likely cause | Action |
|---|---|---|
| Performer **stopped** after consecutive system exceptions | Core banking down, or the credential is wrong | `GET /health`; check for 401s in the log. If down, raise an incident with the core banking team. When it's back up, **Retry** the Failed (Application) items |
| Many **Failed (Business)** from one branch | Bad manifest | Send the reasons (export the queue items) to the branch; they resubmit with **new** IDs or corrected data |
| Items **Abandoned** | Robot crashed mid-item | Check the core-banking audit for the ID; if POSTed, Retry is safe (idempotent) |
| Loan Desk errors, screenshots in `Exceptions_Screenshots` | Legacy app instability or a changed selector | If one-off, nothing (the retries handle it). If every item fails, check the selector in the Object Repository |
| Job **Pending** for a long time | No runtime available / robot offline | Monitoring → Robots; check the machine is on and Assistant is connected |
| Review job **Suspended** for > 1 business day | Task not worked | Remind the reviewers; reassign the task in Action Center |

## How to…
* **Retry items:** Queue → filter Status = Failed, Exception = Application → select → **Retry**.
* **Change a threshold:** Assets → edit `MapleLoan_*Threshold` (with an approved change ticket). It takes effect at the next job start.
* **Rotate an API key:** generate the new key → update the Credential asset → restart the jobs. Never paste keys into tickets or chat.
* **Roll back a release:** Processes → MapleLoan.Performer → **Edit → Package version** → previous version.
* **Stop safely:** Jobs → **Stop** (finishes the current item). Use **Kill** only if it's stuck.

## Escalation
L1 (you): checks above, retries, reruns → L2 RPA dev: code/selector fixes → target application team (core banking / Loan Desk) → incident manager for customer impact or SLA breach.

## Incident record
Use `incidents/INC-TEMPLATE.md`. Every incident gets a timeline, impact, root cause and a prevention action.
