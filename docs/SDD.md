# Solution Design Document: MapleLoan Small-Business Loan Intake

| | |
|---|---|
| Version | 1.0 (update as you build) |
| Author | Jamie Rowe |
| Status | Lab / portfolio, with fictional bank and data |
| Related | `PDD.md` (business process), `RUNBOOK.md` (support), `TRACEABILITY.md` |

## 1. Purpose and scope
Branches send a daily Excel manifest of small-business loan applications, with one PDF per application. Today staff key each one into core banking and the legacy **Maple Loan Desk**. MapleLoan automates the work end to end: validation, document check, risk scoring, routing, recording, human review of high-risk or high-value loans, and daily reporting.

**In scope:** manifest intake, validation, PDF/DU extraction, core-banking API, Loan Desk UI entry, Action Center review, AI summary, reporting.
**Out of scope:** credit policy changes, disbursement, customer communications.

## 2. Architecture
See the diagram in `LECTURE.md` and `diagrams/` (add your Maestro screenshot here).

| Component | Kind | Robot | Trigger | Inputs | Outputs |
|---|---|---|---|---|---|
| MapleLoan.Common | Library 1.x | n/a | n/a | n/a | Validation, MaskPII, ExtractPdfFields, CallMapleApi, ClassifyApiResponse, Desk_Login, Desk_RecordDecision |
| MapleLoan.Dispatcher | Process | Unattended | Time, weekdays 07:00 ET | Manifest (asset path) | Intake queue items (Reference = ApplicationId, ManifestSha256) |
| MapleLoan.Performer | REFramework | Unattended | Queue trigger (Intake) | Queue item, PDF, assets | Core-banking record + decision, Loan Desk entry, Review queue item |
| MapleLoan.ReviewOrchestrator | Orchestration (long-running) | Unattended | Queue trigger (Review) | Review item | Agent summary, Action Center task, final decision |
| LoanReviewAssistant | AI agent | Serverless/agent | Run Job | Masked application facts | Summary, recommendation, key risks |
| MapleLoan.Reporter | Process | Unattended | Time, weekdays 17:00 ET | Reports API | HTML + Excel daily report |
| MapleLoan.StatusLookup | Process | Attended | Assistant | Application ID | Status message |

## 3. Processing rules (Performer)
The checks run in this order, cheapest and safest first, and nothing is written before every check passes:
1. Validate the fields (ID formats; amount 5,000–2,000,000; term 6–120 whole months; revenue > 0)
2. The PDF exists
3. The PDF fields (DU, or regex fallback) match the manifest: ID, customer, amount, and 4 fields found or confidence ≥ 0.8
4. The customer exists and KYC = Verified
5. POST the application (risk score returned; an identical replay is OK)
6. Route: risk ≥ `RiskDeclineThreshold` → **Declined**; amount > `ReviewAmountThreshold` or risk ≥ `RiskReviewThreshold` → **PendingReview**; otherwise **AutoApproved**
7. PATCH the decision
8. Record it in the Loan Desk, read the confirmation `LD-######`
9. PendingReview → add a review queue item

Thresholds are Orchestrator assets, so the business can change them without a release.

## 4. Exception matrix

| Condition | Type | Robot action | Retry | Owner |
|---|---|---|---|---|
| Validation fails | Business | Fail item with reason | No | Branch fixes data |
| PDF missing / mismatch / low DU confidence | Business | Fail item | No | Branch / ops |
| Customer 404, KYC not Verified | Business | Fail item | No | KYC team |
| API 409/422 | Business | Fail item | No | Ops |
| API 0 (timeout/refused), 5xx, 429 | System | Screenshot, fail (Application), recover | Queue ×2 | Support if repeated |
| API 401/403 | System | As above; circuit breaker stops the job fast | Queue ×2 | Support fixes the credential asset |
| Loan Desk error page / session expired / element missing | System | Kill browser, re-login | Queue ×2 | Support if repeated |
| 3 consecutive system exceptions | n/a | Stop job (MaxConsecutiveSystemExceptions) | n/a | Support (incident) |

## 5. Idempotency and data integrity
* Queue **unique references** stop the same application being queued twice.
* The API **replays** an identical POST (200, `replayed: true`) and returns **409** for the same ID with different data.
* The decision PATCH is a no-op if the decision is unchanged; invalid state transitions return 409.
* The Loan Desk shows the **existing confirmation** for an identical entry.
* The manifest SHA-256 is stored on every item, which ties every transaction to its source file.

## 6. Security and compliance
* **Secrets:** Credential assets only (API keys per role, desk login). Decoded only at use (HTTP call, Type Into Secure text). Never written to logs, Config.xlsx or Git.
* **Least privilege:** the Performer uses the *bot* key (route only), the ReviewOrchestrator uses the *reviewer* key after a human decision, and the Reporter and StatusLookup use the *auditor* key (read-only). The bot key is denied approval (403), which is segregation of duties.
* **Data minimisation:** the API masks identifiers for non-reviewers, the robot masks PII before logging, and the agent receives only masked, minimal fields.
* **Auditability:** the API audit trail (role, actor, action, outcome, timestamp), Orchestrator job logs with custom fields, queue history, and Action Center task history (who approved).
* **Input validation in depth:** robot, API (pydantic, 422) and Loan Desk (client JS + server).
* **Secure coding:** JSON built with a serializer, parameterised SQL, constant-time key compare, HTML escaping, HttpOnly/SameSite cookies.

## 7. Non-functional requirements
| NFR | Design |
|---|---|
| Throughput | About 30–60 s per item on 1 runtime; scale out by adding runtimes (queue trigger allows parallel Performers) |
| Availability | Queue-based, so nothing is lost if a robot fails; retries + circuit breaker |
| Recoverability | REFramework recovery; idempotent writes; manual retry of Application failures |
| Maintainability | Shared library + Object Repository; Config/assets instead of hard-coding; Workflow Analyzer |
| Observability | Log fields, transaction progress, dashboard, alerts |

## 8. Environments and deployment
DEV = your Studio + Personal Workspace; TEST/PROD = Orchestrator folders (a real bank would use separate tenants). CI: analyze + pack. CD: manual `deploy.yml` with an External Application and a required-reviewer environment. Rollback: select the previous process version.

## 9. Risks and decisions
| Decision / risk | Rationale / mitigation |
|---|---|
| UI automation for the Loan Desk | The system has no API. Stable ids + Object Repository + Check App State |
| DU with a regex fallback | Keeps the business running if the DU service is unavailable (Config switch) |
| Agent recommends, human decides | Regulatory expectation for credit decisions; the agent has no write access |
| Single unattended runtime (Community) | Jobs queue up. The design scales horizontally without code change |
| Maestro vs queue triggers | Queue triggers are enough for the robot chain. Maestro adds process-level visibility across robots, agent and people, and long-running state |
