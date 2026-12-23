<a id="readme-top"></a>

# MapleLoan: UiPath RPA for small-business loan intake

[![CI](https://github.com/jamierowe15/maple-rpa-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/jamierowe15/maple-rpa-lab/actions/workflows/ci.yml)

A production-style **UiPath** solution for a fictional bank, built as a hands-on lab. It has a Dispatcher/Performer **REFramework** design on **Orchestrator queues and assets**, a shared **library**, UI automation of a legacy web app, REST API integration, **Action Center** human review in a long-running workflow, **Document Understanding**, an **AI agent** and a **Maestro** model, all delivered through **GitHub Actions CI/CD with UiPath CLI**.

> All bank names, customers and documents are fictional test data.

| Status | Story |
|---|---|
| 🚧 | Day 0: environment, Orchestrator provisioning |
| 🚧 | Day 1: MapleLoan.Common library, Dispatcher |
| 🚧 | Day 2: Performer (REFramework): validation, PDF, API, routing, Loan Desk UI, recovery |
| 🚧 | Day 3: triggers, attended StatusLookup, tests + Workflow Analyzer, incident drill |
| 🚧 | Day 4: ReviewOrchestrator (Action Center), Document Understanding |
| 🚧 | Day 5: AI agent, Maestro, Reporter (VB.NET), CI/CD deploy, docs |

(Change 🚧 to ✅ as you finish each day, and add screenshots below.)

<!-- polish:demo:start -->
<p align="center"><img src=".github/assets/demo.svg" alt="Live run of this lab" width="90%"></p>
<p align="center"><sub>Real output, recorded automatically by GitHub Actions on every change (<a href=".github/workflows/demo.yml">demo workflow</a>)</sub></p>
<!-- polish:demo:end -->

<!-- polish:toc:start -->
## 📑 Contents

- [Architecture](#-architecture)
- [What's tested automatically (CI)](#-whats-tested-automatically-ci)
- [Run it](#-run-it)
- [Security notes](#-security-notes)
- [Architecture diagram](#-architecture-diagram)
- [Roadmap](#-roadmap)
- [License](#-license)
<!-- polish:toc:end -->

## 🏗️ Architecture

| Bot | Type | Trigger | Job |
|---|---|---|---|
| MapleLoan.Dispatcher | Unattended | 07:00 weekdays | Manifest → `MapleLoan_Intake` queue (unique references, SHA-256 fingerprint) |
| MapleLoan.Performer | Unattended, REFramework | Queue trigger | Validate → PDF/DU check → core banking API → route → record in the legacy Loan Desk (UI) |
| MapleLoan.ReviewOrchestrator | Long-running | Queue trigger | AI summary → Action Center task → human decision → apply with the reviewer key |
| MapleLoan.Reporter | Unattended | 17:00 weekdays | Daily summary (VB.NET Invoke Code) → HTML + Excel |
| MapleLoan.StatusLookup | Attended (Assistant) | On demand | Status lookup for branch staff |
| MapleLoan.Common | Library | n/a | Validation, PII masking, PDF extraction, API client, Loan Desk UI + Object Repository |

The **mock bank** (`api/`, Python FastAPI) provides a REST API with role-based API keys (bot / reviewer / auditor / admin), an audit trail, idempotent writes, a fault-injection switch, and a deliberately legacy **Loan Desk** web UI with no API.

## 🧪 What's tested automatically (CI)
* API: RBAC, masking, idempotency, the state machine, chaos (pytest)
* **End-to-end spec:** `tools/reference_bot.py` processes the sample manifest and `tools/verify_run.py` checks every row against the answer key (23 / 23)
* **Every Invoke Code snippet** (C# and VB.NET) compiled and unit-tested outside Studio (40+ checks)
* C audit-fingerprint tool vs zlib
* Windows job: **UiPath CLI** `package analyze` + `package pack` for every Studio project
* Manual **deploy** to Orchestrator via External Application, behind an approval environment

## 🚀 Run it
```
setup.cmd          # installs, tests, creates GitHub repo + backlog, starts the mock bank
run-api.cmd        # start the mock bank later
verify.cmd         # after a robot run: compare results with the answer key
chaos.cmd -ApiRate 1   # simulate an outage (incident drill)
```
Full guide: **docs/LECTURE.md** · Design: [SDD](docs/SDD.md) · [PDD](docs/PDD.md) · [Runbook](docs/RUNBOOK.md) · [Traceability](docs/TRACEABILITY.md)

## 🔒 Security notes
Secrets live only in Orchestrator Credential assets and the git-ignored `api/.env` / `local/`. Each bot uses a least-privilege key, and the routing bot cannot approve loans (HTTP 403), which enforces segregation of duties. PII is masked before logging and before anything reaches the AI agent.

<!-- polish:diagram -->
## 🏗️ Architecture diagram

```mermaid
flowchart LR
  MAN[/"Daily manifest"/] --> D["Dispatcher - 07:00 weekdays"]
  D --> Q[("Orchestrator queue MapleLoan_Intake")]
  Q --> P["Performer - REFramework: validate, PDF / DU, route"]
  P --> API["Mock bank API - FastAPI, role-based keys, audit"]
  P --> LD["Legacy Loan Desk web UI"]
  Q --> RO["ReviewOrchestrator"]
  RO --> AC["Action Center: human decision"]
  AC --> API
  REP["Reporter - 17:00"] --> OUT[/"HTML + Excel summary"/]
  SL["StatusLookup - attended"] --> API
  LIB["MapleLoan.Common library"] -.-> P
  CICD["GitHub Actions + UiPath CLI"] -.-> Q
```

<!-- polish:roadmap -->
## 🗺️ Roadmap

- [ ] More scenarios and automation
- [ ] Run-history dashboard
- [ ] One-click installer

## 📄 License

[MIT](LICENSE) © 2026 Jamie Rowe

<!-- polish:footer:start -->
---

<p align="center">Built by <a href="https://github.com/jamierowe15">Jamie Rowe</a> · <a href="https://github.com/jamierowe15?tab=repositories">More projects</a> · <a href="#readme-top">Back to top ↑</a></p>
<!-- polish:footer:end -->
