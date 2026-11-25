# Requirements Traceability: TD Software Engineer I (R_1519716) → MapleLoan lab

Every line of the posting's *Experience and/or Education* and *Preferred* sections is listed, followed by the main accountabilities. Each line names the evidence in this repo and the lab step that produces it. Tick the box when you've done it.

**Coverage legend:** ✅ built and tested in the lab · 🟡 covered at design or knowledge level (it needs a licence or product you may not have) · 📄 documented knowledge

## Experience / Education

| # | Posting requirement | Evidence in this repo | Lab step | Done |
|---|---|---|---|---|
| 1 | Undergraduate or postgraduate degree, or technical certificate | Centennial College diploma (Computer Systems Technician – Networking, 2026) | n/a | ✅ |
| 2 | Strong academic background, such as CS or engineering | Diploma coursework + portfolio (CreditLens, LendFlow, BBHub-lite, Maple Ops Automation Lab) | n/a | ✅ |
| 3 | 2–4 years of RPA or software engineering experience, including **hands-on UiPath development** | 6 UiPath projects, library, tests, CI history in this repo; coding since 2019 | Days 1–5 | ☐ |
| 4 | **UiPath Studio and Orchestrator:** workflows | Dispatcher, Performer, ReviewOrchestrator, Reporter, StatusLookup | Days 1–5 | ☐ |
| 5 | …libraries | `MapleLoan.Common` (v1.x on the tenant feed, semantic versioning, Object Repository) | 1.1–1.5 | ☐ |
| 6 | …queues | `MapleLoan_Intake`, `MapleLoan_Review`; unique references, auto-retry, progress, output | 0.4, 1.6, 2.4 | ☐ |
| 7 | …assets | 9 Text/Integer/Bool + 4 Credential assets; Config.xlsx Assets sheet | 0.4, 2.2 | ☐ |
| 8 | …scheduling | Time triggers (07:00, 17:00, America/Toronto) + queue triggers | 3.1 | ☐ |
| 9 | …deployment | Publish to feeds, processes in a folder, versions/rollback, UiPath CLI deploy workflow | 1.5, 5.4 | ☐ |
| 10 | …attended/unattended automation management | Attended StatusLookup in Assistant; unattended robot, machine template, runtimes | 0.5, 3.2 | ☐ |
| 11 | **REFramework:** transaction processing | Performer: Get Transaction Item → Process → Set Transaction Status | 2.1–2.5 | ☐ |
| 12 | …exception handling | Business vs system classification (`ClassifyApiStatus.cs`, Throw BRE), screenshots | 2.4, 2.6 | ☐ |
| 13 | …logging | Add/Remove Log Fields (ApplicationId, Route, RiskScore), masked messages, transaction progress | 2.4 | ☐ |
| 14 | …recovery | Kill/close/re-init + re-login; queue retry; MaxConsecutiveSystemExceptions circuit breaker; chaos tests | 2.3, 2.6 | ☐ |
| 15 | Solution design | `docs/SDD.md` + `docs/PDD.md` (architecture, components, exception matrix, NFRs) | 5.5 | ☐ |
| 16 | Application/API integration | REST client (`CallMapleApi.cs`), JSON serializer, idempotent POST, status-code handling; UI integration with the Loan Desk | 2.4 | ☐ |
| 17 | Multi-bot architecture | Dispatcher → Performer → ReviewOrchestrator → Reporter, queue-triggered hand-offs | 3.1 | ☐ |
| 18 | Exception handling, logging, recovery, **production support** | `docs/RUNBOOK.md`, incident drill `docs/incidents/INC-0001.md`, alerts | 3.4 | ☐ |
| 19 | Familiarity with **UiPath Maestro** (asset) | BPMN model of the end-to-end process | 5.2 | ☐ |
| 20 | …**AI Agents** | `LoanReviewAssistant` agent (prompt, schema, evaluations, guardrails), called by Run Job | 5.1 | ☐ |
| 21 | …**Action Center** | Form tasks + Wait for Form Task and Resume (long-running, persistence) | 4.1 | ☐ |
| 22 | …**Document Understanding** | DU project with generative extraction, confidence threshold, regex fallback | 4.2 | ☐ |
| 23 | …**Action apps** | Stretch: app-based review task | 4.3 | ☐ |
| 24 | Understanding of **data protection** | Role-based masking in the API, MaskPII before logging, no PII to the agent | A12, 2.4 | ✅ (code) |
| 25 | …**access controls** | 4 API roles, least-privilege keys per bot, folder roles, external app scopes, 403 tests | A12, 0.4 | ✅ (code) |
| 26 | …**auditability** | API audit table (role, actor, action, outcome), manifest SHA-256 on every item, Orchestrator audit | A12, 2.5 | ✅ (code) |
| 27 | …**exception handling** | See 12 + `docs/SDD.md` exception matrix | 2.4 | ☐ |
| 28 | **Agile** | Backlog with story points, acceptance criteria, sprint per day, PR per story | all | ☐ |
| 29 | **JIRA** | `tools/jira/jira_import.csv` → free Jira Cloud import; GitHub Issues mirror | 5.5 | ☐ |
| 30 | **Confluence** | SDD/runbook copied into a Confluence space | 5.5 | ☐ |
| 31 | **SharePoint Workflows** | 🟡 Optional Power Automate + SharePoint list (MRPA-21); retirement path in BLUEPRISM-MAPPING | 5.6 | ☐ |
| 32 | **GitHub** | This repo, branches, PR template, protected `main` | all | ☐ |
| 33 | **CI/CD within the SDLC** | `ci.yml` (tests, analyzer, pack), `deploy.yml` (UiPath CLI deploy, approval gate) | 3.3, 5.4 | ✅ (pipeline) |
| 34 | **Power Apps** (asset) | 🟡 Optional (MRPA-21) / 📄 mapping doc | 5.6 | ☐ |
| 35 | **Blue Prism** knowledge (asset) | 📄 `docs/BLUEPRISM-MAPPING.md` | A19 | ✅ |
| 36 | **C** (asset) | `tools/checksum/crc32.c` audit fingerprint tool, built and tested in CI | n/a | ✅ |
| 37 | **C++** (asset) | 🟡 Not built; C covers systems-language basics | n/a | n/a |
| 38 | **Python** (asset) | Mock bank (FastAPI), test-data generator, reference bot, verifier, pytest suite | n/a | ✅ |
| 39 | **JavaScript** (asset) | Ops dashboard (fetch, DOM), Loan Desk client-side validation | n/a | ✅ |
| 40 | **VB.NET** (asset) | `BuildDailySummary.vb` (Invoke Code, VBNet) in the Reporter, compiled + tested in CI | 5.3 | ✅ (code) |
| 41 | **C#** (asset) | 9 Invoke Code snippets, all projects in C#, compiled + 40 tests in CI | 1.2 | ✅ (code) |
| 42 | Preferred: **UiPath Certifications** or Agentic certification | UiPath Academy path + Automation Developer Associate exam | 5.7 | ☐ |

## Accountabilities (sample: the ones interviewers probe)

| Accountability | Where you demonstrate it |
|---|---|
| Develop new features + unit/component tests | Library test cases (data-driven), RouteDecision tests, component run vs mock bank |
| Small enhancements and break/fix, peer code review | PR template checklist, Workflow Diff, branch per story |
| Coding/story estimates | Story points in backlog.json / Jira |
| Document and verify components, security, integration, operability | SDD, SECURITY section, RUNBOOK |
| Quality management reviews of designs/prototypes | SDD review checklist; PR reviews |
| Defect-free code consistent with standards | Workflow Analyzer gate + CI |
| Incident management: analyze, impact assessment, communication | INC-0001 drill (3.4) |
| Secure coding practices | Serializer JSON, SecureString, no secrets in Git, input validation in 3 layers |
| Technical risks and lessons learned documented | SDD "Risks & decisions" + incident "Prevention" |
| Escalate non-standard, high-risk activities | Business exceptions + Action Center human review for high-value/high-risk loans |
