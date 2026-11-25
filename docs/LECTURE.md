# MapleLoan RPA Lab: Lecture and Step-by-Step Guide

**Target role:** TD Software Engineer I, UiPath / RPA (R_1519716)
**What you build:** a production-style UiPath solution for a fictional bank. Six robots, two queues, a library, human review in Action Center, Document Understanding, an AI agent, Maestro, CI/CD, plus the documentation a bank expects.
**Time:** Day 0 setup takes about 2 hours, then 5 lab days of about 4–6 hours each.
**Cost:** $0. You need UiPath Automation Cloud Community, which includes Studio, 1 unattended robot, Action Center, Apps, Document Understanding, Agent Builder and Maestro (preview), plus GitHub.

> Every name, number and document in this lab is fictional. "Maple Bank" is not a real bank, and none of this data belongs to a real customer.

---

## How to use this guide

* **Part A** is the lecture. Read each section before the lab day that uses it (each day lists what to read).
* **Part B** is the lab, broken into numbered steps. Each step tells you what to click, what to type and what you should see.
* **Part C** is interview preparation: questions TD is likely to ask, with model answers based on what you built.
* **Part D** is troubleshooting.

When something in Studio looks slightly different from this guide, trust Studio. UiPath renames panels between versions, but the activity names used here are current. Search for them in the **Activities** panel.

The GitHub Issues that `setup.cmd` created (MRPA-1 … MRPA-21) are your sprint backlog. Work one issue per branch, open a PR, let CI go green, then merge. That way the repo history itself is evidence of "Agile, JIRA, GitHub, CI/CD within the SDLC".

---

## The architecture you are building

```
                         ┌───────────────────────── UiPath Automation Cloud (Community) ──────────────────────────┐
  input\                 │  Orchestrator  folder: MapleLoan                                                        │
  Daily_Loan_Manifest ──►│   Queues: MapleLoan_Intake, MapleLoan_Review     Assets: URLs, thresholds, credentials │
  documents\*.pdf        │   Triggers: time (07:00, 17:00) + queue triggers  Logs, alerts, audit                  │
                         │  Action Center (credit review tasks)   Agent Builder (Loan Review Assistant)  Maestro  │
                         └──────────▲───────────────▲──────────────────▲───────────────────▲──────────────────────┘
                                    │               │                  │                   │
   your Windows PC  ┌───────────────┴───┐  ┌────────┴─────────┐  ┌─────┴────────────┐  ┌───┴──────────────┐
   (unattended      │ MapleLoan.        │  │ MapleLoan.       │  │ MapleLoan.       │  │ MapleLoan.       │
    robot)          │ Dispatcher        │─►│ Performer        │─►│ ReviewOrchestr.  │  │ Reporter (17:00) │
                    │ Excel → queue     │  │ REFramework      │  │ long-running,    │  │ VB.NET summary   │
                    └───────────────────┘  │ validate, PDF/DU,│  │ Action Center +  │  └──────────────────┘
                    ┌───────────────────┐  │ API, route, UI   │  │ AI agent         │
                    │ MapleLoan.        │  └───┬──────────┬───┘  └───┬──────────────┘
                    │ StatusLookup      │      │ REST     │ UI       │ REST + UI
                    │ (attended,        │      ▼          ▼          ▼
                    │  UiPath Assistant)│  ┌──────────────────────────────────────┐
                    └───────────────────┘  │ Maple Core Banking (mock, localhost) │
                       all use ──────────► │  /api/v1  REST, API keys + roles     │
                    MapleLoan.Common       │  /desk    legacy UI, no API          │
                    (library v1.x)         │  audit trail, chaos switch           │
                                           └──────────────────────────────────────┘
```

| Component | Type | Trigger | What it does |
|---|---|---|---|
| MapleLoan.Common | Library | n/a | Validation, PII masking, PDF field extraction, API client, response classifier, Loan Desk UI workflows |
| MapleLoan.Dispatcher | Process (unattended) | Time trigger, weekdays 07:00 | Reads the manifest and adds one queue item per row (unique reference = ApplicationId) |
| MapleLoan.Performer | REFramework process (unattended) | Queue trigger on MapleLoan_Intake | Validates the application, checks the PDF, calls core banking, routes it, records it in the Loan Desk |
| MapleLoan.ReviewOrchestrator | Orchestration process (long-running) | Queue trigger on MapleLoan_Review | Gets an AI summary, creates an Action Center task, waits for a human, then applies the decision |
| MapleLoan.Reporter | Process (unattended) | Time trigger, weekdays 17:00 | Daily summary (VB.NET Invoke Code) written to Excel and HTML |
| MapleLoan.StatusLookup | Process (attended) | Started by a person in UiPath Assistant | Looks up an application's status for branch staff |

---

# PART A: LECTURE

## A1. RPA and the UiPath platform

**RPA (robotic process automation)** is software that does rule-based computer work the way a person would: it reads files, types into screens, clicks buttons and calls APIs. Banks use it where systems don't talk to each other, such as an old line-of-business app with no API, or a spreadsheet that arrives every morning. It is also used where a process needs to run 24/7 with a full audit trail.

The UiPath products you will touch:

| Product | What it is | Where you use it in this lab |
|---|---|---|
| **Studio** | Desktop IDE where you build workflows (.xaml) | Every day |
| **Robot** | The engine that runs a package; attended (with a person) or unattended (on its own) | Every run |
| **Assistant** | The robot's tray app; people start attended automations from it | StatusLookup |
| **Orchestrator** | Web control room: packages, processes, jobs, triggers, queues, assets, logs, machines, robots, folders, roles | Every day |
| **Action Center** | Inbox where people complete tasks that robots create (human-in-the-loop) | ReviewOrchestrator |
| **Apps** | Low-code UI builder; "Action apps" are richer Action Center task screens | Stretch story |
| **Document Understanding (DU)** | AI extraction of data from documents (digitize → classify → extract → validate) | Performer, Day 4 |
| **Agent Builder / AI Agents** | Build LLM-powered agents with tools, context and guardrails | Day 5 |
| **Maestro** | Orchestrates long-running business processes across robots, agents and people (BPMN) | Day 5 |
| **Studio Web** | Browser version of Studio; agents are built here | Day 5 |
| **UiPath CLI** | Command line tool to analyze, pack, test and deploy packages (used by CI/CD) | Day 5 |

## A2. Attended vs unattended, robots, machines, folders

* **Attended automation** runs on a person's machine while they are signed in, and is started by them, usually from Assistant. Example: StatusLookup.
* **Unattended automation** runs with no person present. Orchestrator starts it on a machine, signing in to Windows with stored credentials if it needs to, either from a trigger or on demand. Examples: Dispatcher, Performer, Reporter.
* **Machine** is the Orchestrator object representing a computer, or a template for a group of computers. It provides **runtimes** (licenses to run jobs). Your Community tenant includes **1 unattended runtime**, so only one unattended job runs at a time, and the others wait in *Pending*.
* **Robot account / unattended setup** is the Windows identity the robot uses (domain\user and password). Orchestrator stores the password.
* **Modern folders** are the unit of isolation and access control. Processes, queues, assets and triggers live in a folder, and users, robots and external apps are *assigned* to a folder with a role. In a bank you would typically have separate folders, or even tenants, for DEV, UAT and PROD.

**Attended/unattended automation management** (the posting's wording) means doing all of this: publishing to the right feed, creating the process in the right folder, assigning attended users or unattended robots, setting triggers, watching jobs, and stopping or killing them safely.

## A3. Orchestrator objects you must know cold

| Object | Meaning |
|---|---|
| **Package** | A versioned .nupkg of your project (produced by *Publish*). |
| **Process** | A package version deployed in a folder, plus its entry point and input defaults. Jobs run processes. |
| **Job** | One execution of a process. States: Pending, Running, Successful, Faulted, Stopped, Suspended (long-running), Resumed. |
| **Trigger** | A time trigger (cron, with a time zone) or a queue trigger (starts jobs when items are waiting). |
| **Queue / queue item** | A work list. Each item has **Specific Content** (input fields), an optional **Reference**, priority, deadline and status. |
| **Asset** | A configuration value: Text, Integer, Bool or **Credential** (username + password, encrypted). It can be global or per robot. |
| **Library** | A reusable package of workflows that other projects reference as activities. |
| **Logs** | Robot logs (with your custom fields) and audit logs (who changed what in Orchestrator). |
| **Alerts** | Notifications about faulted jobs, failed queue items, SLA breaches and so on. |

## A4. Queues in depth

Queues are the heart of scalable RPA.

* **Statuses:** *New → In Progress → Successful / Failed / Abandoned*. *Retried* marks the original item when Orchestrator makes a retry copy. *Postponed* and *Deleted* also exist.
* **Failed** items carry an exception type. A **Business** exception means the data is wrong, so a retry won't help and it isn't retried. An **Application** (system) exception means something broke, so it is auto-retried if the queue allows.
* **Auto retry** with **Max # retries** (2 in this lab) is set on the queue. Because Orchestrator handles retries, REFramework's own `MaxRetryNumber` must be **0** when you use queues. That is a classic exam and interview question.
* **Enforce unique references:** the queue rejects a second item with the same Reference (ApplicationId), so a manifest re-sent by mistake can't create duplicate loans. This is your first line of **idempotency**.
* **Abandoned:** an item sat *In Progress* for more than 24 hours, for example because the robot crashed mid-item. Watch for these in production.
* **SLA / risk SLA:** the queue can alert when items wait too long.
* **Transaction progress** is a free-text status that a robot writes while working an item. It is visible in Orchestrator and useful when supporting an incident.
* **Output data** is a dictionary the robot attaches when it marks an item Successful.

## A5. Dispatcher / Performer and multi-bot architecture

Split the work into roles:

* **Dispatcher** collects work and only adds queue items. It is cheap, fast and safe to re-run.
* **Performer** takes one item at a time and does the real work. It can scale out: with more runtimes, a queue trigger starts several Performer jobs in parallel, and each one gets different items because Orchestrator locks an item once it is *In Progress*.
* **Specialised bots** for later stages: the ReviewOrchestrator handles the human step, and the Reporter produces the summary.

Why banks like this:
1. **Resilience.** If the Performer crashes, nothing is lost. The items are still in the queue.
2. **Scalability.** Add runtimes, not code.
3. **Auditability.** Every unit of work has an ID, a status, timestamps and an exception reason.
4. **Separation of duties.** The robot that routes a loan is a different robot, using a different key, from the one that applies a human's approval.

## A6. REFramework (Robotic Enterprise Framework)

REFramework is UiPath's template for transactional unattended processes. It is a **state machine** with four states:

```
 ┌──────────────┐ success ┌──────────────────────┐ item found ┌───────────────────────┐
 │ Initialization│───────►│ Get Transaction Data │──────────►│ Process Transaction   │
 └──────┬───────┘         └──────────┬───────────┘◄──────────┤ (Process.xaml)        │
        │ system error               │ no more data           │ success / business /  │
        ▼                            ▼                        │ system exception      │
 ┌──────────────┐◄───────────────────┘                        └──────────┬────────────┘
 │  End Process │◄────── system exception → back to Initialization ──────┘
 └──────────────┘        (close & kill apps, re-open, log in again = RECOVERY)
```

| File | Purpose |
|---|---|
| `Main.xaml` | The state machine |
| `Data\Config.xlsx` | **Settings**, **Constants** and **Assets** sheets, loaded into the `Config` dictionary |
| `Framework\InitAllSettings.xaml` | Reads Config.xlsx and fetches the Orchestrator assets named in the Assets sheet |
| `Framework\InitAllApplications.xaml` | Opens and logs in to applications (here, the Loan Desk) |
| `Framework\GetTransactionData.xaml` | Get Transaction Item from the queue (or a row from a table) |
| `Process.xaml` | **Your business logic for one transaction** |
| `Framework\SetTransactionStatus.xaml` | Marks the item Successful / Failed (Business) / Failed (Application), logs, takes a screenshot on errors |
| `Framework\CloseAllApplications.xaml` / `KillAllProcesses.xaml` | Graceful close / forced kill, used in recovery |
| `Tests\` | Template test cases |

Key settings:
* `MaxRetryNumber` is the framework's own retry count. Set it to **0** with queues, because the queue retries instead.
* `MaxConsecutiveSystemExceptions` is a **circuit breaker**. After N system exceptions in a row the job stops instead of failing every remaining item. If core banking is down, failing 500 items helps nobody.
* Assets sheet: the *Name* column becomes the Config key, and the *Asset* column is the Orchestrator asset name. Credential assets are not read here: you store the credential's **name** in Settings and fetch it with **Get Credential** where it is needed.

## A7. Business vs system exceptions: the most important table in RPA

| | Business exception (`BusinessRuleException`) | System / application exception (`Exception`) |
|---|---|---|
| Meaning | The data or the case breaks a rule | Something technical broke |
| Example | Amount out of range, customer not found, KYC expired, PDF doesn't match | API 503, timeout, Loan Desk error page, session expired, element not found |
| Retry? | **No**, because the same data gives the same answer | **Yes**, through queue auto-retry, after recovery |
| Robot action | Mark Failed (Business) with a clear reason, then go to the next item | Screenshot, mark Failed (Application), close and kill apps, re-initialise |
| Who acts | The business, which fixes the data and resubmits | Production support, if it keeps happening |
| This lab | 9 of the 23 sample items | Created with `chaos.cmd` |

And 401/403? The credential is wrong. Retrying item after item won't fix it, so it is classified as a system exception, and `MaxConsecutiveSystemExceptions` stops the job quickly so a human can fix the asset. That is a good nuance to mention in an interview.

## A8. Logging and monitoring

* **Log levels:** Trace < Info < Warn < Error < Fatal. Production robots usually log at Info.
* **Log Message** writes one entry. **Add Log Fields** attaches custom fields (ApplicationId, Route, RiskScore) to *every* following log line until **Remove Log Fields**. Support can then filter every log for one application.
* **Never log secrets or PII.** Mask it first (MaskPII). REFramework's default messages are safe; your own messages are your responsibility.
* **Transaction progress** on the queue item tells you how far the robot got.
* **Orchestrator alerts** cover faulted jobs and failed items. Subscribe to them.

## A9. UI automation essentials

* **Use Application/Browser** is the modern scope. It opens or attaches to an app, and the activities inside it target elements.
* **Selectors** are XML descriptions of an element (`<webctrl id='btnSave' tag='BUTTON' />`). Use *stable* attributes such as ids and names, never positions or indexes. The Loan Desk gives every element an id on purpose.
* **Object Repository** stores your UI elements (screens and elements) in one place, so a selector fix in one place fixes every workflow. In a library it is shared by every bot.
* **Check App State** is the right way to ask "did the page show X or Y?" (for example the success message vs the error banner), with a timeout. It avoids blind Delays.
* **Input methods:** *Simulate* / *ChromiumAPI* are fast and work in the background; *Hardware events* behave most like a person. Use Simulate or ChromiumAPI for web.
* **Secure text:** Type Into has a *Secure text* property that takes a `SecureString`, so passwords never become plain strings in your workflow.

## A10. API integration

* REST basics: method (GET/POST/PATCH), URL, headers, JSON body, status code.
* **Status codes drive the exception type.** See `ClassifyApiStatus.cs`.
* **Timeouts.** Always set one, so a hung call becomes a system exception instead of a stuck robot.
* **Idempotency.** A retry must not create a second loan. This lab enforces it at three layers: unique queue references, an API that replays an identical POST (200 + `replayed: true`), and a Loan Desk that shows the existing confirmation number for a duplicate entry.
* **Build JSON with a serializer, never by gluing strings.** `BuildApplicationJson.cs` shows why (a business name containing quotes).
* **Authentication.** An API key comes from a Credential asset as a SecureString and is decoded only inside the HTTP call.

## A11. Libraries and versioning

* Put anything two bots share in a library: validation, masking, API client, UI workflows and the Object Repository.
* **Semantic versioning:** MAJOR.MINOR.PATCH. Raise MINOR for new workflows and MAJOR when you break arguments.
* Publishing a library puts it on the **tenant library feed**. Processes reference a specific version, and upgrading is a deliberate change: Manage Dependencies, then re-publish the process. That makes changes traceable and lets you roll back.

## A12. Security, data protection, access control, auditability

What a bank's risk partners will ask, and where this lab answers it:

| Control | In this lab |
|---|---|
| No hard-coded secrets | All keys and passwords are Credential assets. `api\.env` and `local\` are git-ignored. |
| Least privilege | 4 API roles: bot (route only), reviewer (approve/decline), auditor (read reports and audit), admin (chaos). Each bot gets only the key it needs. |
| Segregation of duties | The bot key **cannot** approve a PendingReview loan (HTTP 403, tested). Only the reviewer key, used after a human decision, can. |
| Data minimisation | The API masks business number, email and phone for non-reviewers; the robot masks PII before it logs anything. |
| Auditability | Every API call is written to the audit table with role, actor (X-Actor = robot name), action and outcome. Orchestrator adds job logs and audit logs. The manifest's SHA-256 is stored on every queue item. |
| Input validation | Validated in the robot, again by the API (422), and again by the Loan Desk (client and server side). |
| Secure coding | Serializer-built JSON, parameterised SQL in the API, `hmac.compare_digest` for keys, HTML-escaped output, `HttpOnly`/`SameSite` cookies. |

## A13. Testing and quality

* **Test cases in Studio:** right-click a workflow, choose *Create Test Case*, then use **Verify Expression** / **Verify Expression with Operator**. **Data-driven test cases** run the same test with many data variations, such as rows from an Excel file.
* **Unit vs component tests:** a unit test checks one workflow (ValidateApplication); a component test checks the Performer's Process.xaml against the running mock bank.
* **Workflow Analyzer** is static analysis covering naming, empty catches, hard-coded delays and unused variables. You can make it a CI gate.
* **This repo also tests the code you paste into Studio.** Each Invoke Code snippet is compiled and unit-tested in CI, and `reference_bot.py` plus `verify_run.py` prove the business rules end to end.

## A14. SDLC, Git and CI/CD

* Studio has built-in Git: Commit, Push, Pull, branches and Show Changes (the Workflow Diff tool).
* Branch per story: `feature/MRPA-7-performer-process`, then open a PR (the template has a review checklist). CI must be green before you merge.
* **CI** (`.github/workflows/ci.yml`) runs on every push: API tests, end-to-end spec, snippet tests, the C tool and, on Windows, **UiPath CLI `package analyze` + `package pack`** for every Studio project.
* **CD** (`deploy.yml`) is a manual button that runs `uipcli package deploy` with an **External Application** (OAuth client credentials). It never uses your personal password.
* Environments: in a bank, DEV → UAT → PROD, each a different folder or tenant, with approvals in between.

## A15. Human-in-the-loop: Action Center and long-running workflows

* An **orchestration process** (*Supports Persistence = Yes*) can **suspend** while it waits for a person, using no robot while it waits, and **resume** later, possibly on a different robot.
* **Create Form Task** creates an Action Center task with a form and outcome buttons. **Wait for Form Task and Resume** suspends the job until the task is completed.
* **Persistence rule:** everything in scope at a persistence point must be serializable. `SecureString`, `UiElement` and browser objects aren't. So fetch credentials and open the browser **after** the resume, never before.

## A16. Document Understanding

The pipeline is **Digitize** (OCR) → **Classify** (what kind of document) → **Extract** (fields) → **Validate** (a person checks low-confidence fields in Action Center), and each extracted value comes with a **confidence** score.
* Modern DU projects are built in Automation Cloud, either by training/labelling or with **generative extraction** (you describe the fields). The Studio activity **Extract Document Data** returns typed results.
* Business rule: a confidence below a threshold, or a missing field, should go to a person. Never accept it silently.
* Your Community plan includes DU with limits (about 50 docs/hour, 2 pages each). The lab PDFs are 1 page.

## A17. Agentic automation: AI Agents and Maestro

* An **agent** is an LLM with instructions (a system prompt), inputs and outputs (a schema), **tools** (processes, APIs), **context** (documents) and **guardrails**. RPA is deterministic; agents handle judgement and unstructured text.
* **The bank-safe pattern:** the agent *recommends* and a human *decides*. The agent never sees unmasked PII and never holds the approval key.
* **Maestro** models and runs the whole business process as BPMN: robots, agents and people as tasks, gateways for decisions, timers and events, with process-level monitoring.

## A18. Production support and incident management

* **Incident:** an unplanned interruption, such as the Performer faulting because core banking is down.
* Flow: **detect** (alert) → **triage** (impact: how many items, which customers, SLA?) → **communicate** (stakeholders, status updates) → **resolve / work around** → **recover** (retry failed items) → **post-incident review** (root cause, prevention). See `docs/RUNBOOK.md` and `docs/incidents/`.
* **Problem management** finds and removes the root cause, so the same incident doesn't happen again.

## A19. Blue Prism, Power Platform, SharePoint

The posting lists these as assets. `docs/BLUEPRISM-MAPPING.md` maps every concept you used to its Blue Prism and Power Automate equivalent, so you can talk about them credibly.

---

# PART B: THE LAB

Conventions: **bold** means a UI element or activity name, `code` means something you type, and **✔ Check** is what you should see before you move on. All expressions are **C#** (the project language).

## Day 0: Environment (about 2 h) · Issues MRPA-1, MRPA-2, MRPA-3 · Read A1–A3

### 0.1 Run the setup script
1. Unzip the lab to `C:\dev\maple-rpa-lab` (a short path without spaces avoids trouble with long paths).
2. Double-click **`setup.cmd`**. It installs anything missing, builds the environment, runs the automated tests, creates your GitHub repo with the 21 backlog issues, and starts the mock bank.
3. **✔ Check:** three browser tabs open: the API docs (`/docs`), the **Maple Loan Desk** login and the **Ops Dashboard**.
4. Open `local\orchestrator-values.txt`. It holds every value you'll type into Orchestrator, including the generated keys. It is git-ignored; keep it private.
5. Sign in to the Loan Desk by hand with the desk user and password from that file, then enter one test record (for example `MPL-999999`, `C10001`, `1000`). Look at the confirmation page. You are about to teach a robot to do exactly this.

> Keep the **run-api** window open whenever robots run. If you close it, the bank is "down", which is useful on Day 3 but not today.

### 0.2 Look around the mock bank (10 minutes, worth it)
* `/docs` is Swagger. Click **Authorize** and paste the bot key, then try **GET /api/v1/customers/C10001**. Notice the masked business number. Now try the reviewer key: the full number appears. That is **data minimisation by role**.
* Try **PATCH …/decision** with the bot key on a PendingReview application and you get a **403**. That is **segregation of duties**.
* Dashboard: paste the auditor key. Every call you just made is in the audit trail.

### 0.3 UiPath Automation Cloud + Studio
1. Sign up for **UiPath Automation Cloud, Community** at `cloud.uipath.com`. Note your **organization** name and **tenant** (usually `DefaultTenant`) from the URL.
2. In Automation Cloud, download **UiPath Studio** (Community) and install it with the default options.
3. Start **UiPath Assistant** and sign in to the same account. **✔ Check:** the Assistant shows **Connected, Licensed**.
4. Studio → **Settings** → **Design**: set the default language to **C#**.
5. Studio → **Home** → **Tools** → **UiPath Extensions** → install the **Chrome** extension, then enable it in Chrome. Use Chrome as the robot's browser and keep your personal browsing in Edge, because recovery kills `chrome.exe`. If you browse in Chrome, flip this: use Edge for the robot and set `BrowserProcessName` to `msedge`.

### 0.4 Orchestrator: folder, queues, assets
In Orchestrator (Automation Cloud → **Orchestrator**):
1. **Tenant → Folders → Add folder** `MapleLoan`. Assign **your user** to it with the roles *Folder Administrator* and *Automation User*.
2. Open the folder → **Queues → Add queue**, twice:

   | Name | Unique reference | Auto retry | Max # retries |
   |---|---|---|---|
   | `MapleLoan_Intake` | Yes | Yes | 2 |
   | `MapleLoan_Review` | Yes | Yes | 2 |

3. **Assets → Add asset.** Create every asset in `local\orchestrator-values.txt`: 5 Text, 3 Integer, 1 Bool and 4 Credential (for a credential, put the *username* and the key or password as the *password*).
   * Shortcut (optional): `setup.cmd -ProvisionOrchestrator` creates queues and assets through the Orchestrator API with an External Application (instructions are at the top of `tools\orchestrator\Provision-Orchestrator.ps1`). Do it by hand once first, because you need to know the UI.
4. **✔ Check:** 2 queues and 13 assets in the MapleLoan folder.

### 0.5 Unattended robot on your PC
1. **Tenant → Machines → Add machine → Machine template**, named `MAPLE-PC-TEMPLATE`, with **1 unattended runtime**. Copy the **Client ID** and **Client secret**.
2. In UiPath Assistant → **Preferences → Orchestrator settings**, switch the connection type to **Client ID**, paste the URL (`https://cloud.uipath.com/<org>/<tenant>/orchestrator_`) and the ID and secret, then **Connect**.
3. **Tenant → Manage access → your user → Edit → Robot setup → Unattended**: enter your Windows `MACHINE\username` and Windows password. (If you sign in to Windows with a PIN only, set a password for the account first. The robot needs a real password to open a session.)
4. Assign the machine template to the **MapleLoan** folder (Folder → **Machines → Manage machines in folder**).
5. **✔ Check:** Folder → **Robots** (or Monitoring → Robots) shows your robot **Available**.

**Close MRPA-1, 2, 3.** Commit (`git add -A && git commit -m "MRPA-3 Orchestrator provisioned (no secrets)"`).

---

## Day 1: Library + Dispatcher (about 5 h) · MRPA-4, MRPA-5 · Read A4, A5, A11, A12

### 1.1 Create the library
1. Studio → **New → Library**, Name `MapleLoan.Common`, Location `C:\dev\maple-rpa-lab\uipath`, compatibility **Windows**, language **C#**.
2. **Manage Packages**: add `UiPath.PDF.Activities` (Read PDF Text) and `UiPath.WebAPI.Activities` (Deserialize JSON). Keep `UiPath.UIAutomation.Activities` and `UiPath.System.Activities`.
3. Create the folders `Validation`, `Security`, `Documents`, `Api` and `Desk`.

### 1.2 Five Invoke Code workflows
For each row below: **Add → New Sequence** in the folder, add an **Invoke Code** activity, set **Language = CSharp**, then **Edit Arguments** to create exactly the arguments listed in the snippet's `@arg` header (same name, direction and type). Next, **Edit Code**: paste everything *below* the header comments from `uipath\snippets\<file>`. Finally, create the *workflow* arguments with the same names and bind them (`in_X` → `in_X`).

| Workflow | Snippet | Workflow arguments |
|---|---|---|
| `Validation\ValidateApplication.xaml` | `ValidateApplication.cs` | 5 In (String), out_IsValid (Boolean), out_Errors (String), out_Amount (Decimal), out_TermMonths (Int32), out_AnnualRevenue (Decimal) |
| `Security\MaskPII.xaml` | `MaskPII.cs` | in_Text (String), out_Masked (String) |
| `Documents\ExtractPdfFields.xaml` | `ExtractPdfFields.cs` | in_PdfText → out_ApplicationId, out_CustomerId, out_Amount, out_TermMonths, out_FieldsFound |
| `Api\CallMapleApi.xaml` | `CallMapleApi.cs` | in_BaseUrl, in_Method, in_Path, in_JsonBody (String), in_ApiKey (**SecureString**), in_Actor (String), in_TimeoutSeconds (Int32), out_StatusCode (Int32), out_Body (String), out_ElapsedMs (Int32) |
| `Api\ClassifyApiResponse.xaml` | `ClassifyApiStatus.cs` | in_StatusCode, in_Body, in_Operation → out_Category, out_Message |

These snippets already compile and pass 40 tests in CI, so if Studio shows a compile error, check the argument names and types first.

**ClassifyApiResponse.xaml** does one more thing. After the Invoke Code, add a **Switch** (TypeArgument String) on `out_Category`:
* Case `BUSINESS`: **Throw** with Exception = `new BusinessRuleException(out_Message)`
* Case `SYSTEM`: **Throw** with Exception = `new Exception(out_Message)`
* Default (OK): do nothing

Add an **In** argument `in_ThrowOnError` (Boolean, default `true`) and wrap the Switch in **If** `in_ThrowOnError`, so a caller can classify without throwing.

> `BusinessRuleException` lives in `UiPath.Core.Activities`. If Studio underlines it, open the **Imports** panel and add `UiPath.Core.Activities`.

### 1.3 Loan Desk UI workflows (your first UI automation)
Start the mock bank (`run-api.cmd`) and open the Loan Desk login page in Chrome.

**`Desk\Desk_Login.xaml`**. Arguments: `in_DeskUrl` (String), `in_Username` (String), `in_Password` (SecureString).
1. **Use Application/Browser**: indicate the Chrome window. Set **Browser URL** = `in_DeskUrl`, **Open** = `Always`, **Close** = `Never`, and in **Output → UI element** create nothing (we attach by title later). Turn on **Object Repository** capture, so elements go to the library's repository under a screen named *Loan Desk – Login*.
2. Inside: **Type Into** the *User ID* box with `in_Username` (Empty field: Yes). Use **Type Into** for *Password* too, but put `in_Password` in **Secure text** (not Text). **Click** *Sign in*.
3. **Check App State**: target the *Welcome* header (`homeHeader`), with *Wait for*: Appear and a 10 s timeout. In **Target does not appear**, **Throw** `new Exception("Loan Desk login failed - check credential asset MapleLoan_DeskLogin")`.
4. Open each element in the Object Repository and make the selector **strict and simple**: keep `id` (e.g. `<webctrl id='btnLogin' tag='BUTTON' />`) and remove index attributes. Turn **Fuzzy selector** off.

**`Desk\Desk_RecordDecision.xaml`**. In: `in_BaseUrl`, `in_ApplicationId`, `in_CustomerId`, `in_Amount` (Decimal), `in_Decision`, `in_RiskScore` (Int32), `in_Notes`, `in_TimeoutSeconds` (Int32). Out: `out_Confirmation` (String).
1. **Use Application/Browser**, attaching to the existing window: Open = `IfNotOpen`, Close = `Never`, URL = `in_BaseUrl + "/desk/home"`, and in the window selector use title `Maple Loan Desk*`.
2. **Go To URL**: `in_BaseUrl + "/desk/entry"`.
3. **Check App State** for *Entry header* (`entryHeader`), timeout `in_TimeoutSeconds`. If it doesn't appear:
   * add a nested **Check App State** for `btnLogin` → if it appears, **Throw** `new Exception("Loan Desk session expired")` (system, so recovery logs in again);
   * otherwise **Throw** `new Exception("Loan Desk unavailable (systemError page)")`.
4. Use **Type Into** for `txtApplicationId`, `txtCustomerId` and `txtAmount` (value `in_Amount.ToString("F2", System.Globalization.CultureInfo.InvariantCulture)`), then `txtRiskScore` (`in_RiskScore.ToString()`) and `txtNotes`, all with *Empty field*.
5. **Select Item** `ddlDecision` with `in_Decision`.
6. **Click** `btnSave`.
7. **Check App State** for `confirmationNumber` → **Get Text** into `out_Confirmation`. If it doesn't appear: a nested check for `errorMessage` → **Get Text** → **Throw** `new BusinessRuleException("Loan Desk rejected entry: " + msg)`; otherwise throw a system Exception ("Loan Desk did not confirm").
8. **If** `!System.Text.RegularExpressions.Regex.IsMatch(out_Confirmation ?? "", @"^LD-\d{6}$")` → throw a system Exception.

### 1.4 Library test cases
1. Right-click `ValidateApplication.xaml` → **Create Test Case** → `Tests\Test_ValidateApplication.xaml`.
2. Make it **data-driven**: in the test case, **Import test data** from an Excel file you create at `Tests\Data\validation_cases.xlsx` with the columns `AppId, CustId, Amount, Term, Revenue, ExpectedValid, ExpectedErrorContains`. Use the rows from `tools\snippet-tests\TestsCs.cs` (valid, currency formatted, bad ID, blank amount, negative, term 200, fractional term). Studio exposes each column as an argument.
3. In **Then**, add **Verify Expression** with `out_IsValid == ExpectedValid` and **Verify Expression with Operator** with `out_Errors` *Contains* `ExpectedErrorContains`. (For empty expected text, use `string.IsNullOrEmpty(...) || ...`.)
4. Create `Test_MaskPII.xaml` the same way, using an input string with an email, a phone number and a business number.
5. **Test Explorer → Run All**. **✔ Check:** everything is green.

### 1.5 Publish the library
**Publish** → *Orchestrator Tenant Libraries Feed*, version `1.0.0`, with release notes like "Validation, masking, PDF extraction, API client, Loan Desk UI". **✔ Check:** Orchestrator → Tenant → **Libraries** shows MapleLoan.Common 1.0.0.

### 1.6 Dispatcher
1. **New → Process** `MapleLoan.Dispatcher` in `uipath\`, C#.
2. Main.xaml variables: `manifestPath` (String), `sha` (String), `dt` (DataTable), `itemData` (Dictionary<string, object>), `queued`, `skipped` and `duplicates` (Int32 = 0).
3. Activities, top to bottom:
   1. **Get Asset** `MapleLoan_ManifestPath` → `manifestPath` (Folder path `MapleLoan`, or leave it empty when running in the folder).
   2. **Invoke Code** (`ComputeFileSha256.cs`) with in_FilePath = `manifestPath` → `sha`.
   3. **Log Message** Info: `"Manifest " + System.IO.Path.GetFileName(manifestPath) + " sha256=" + sha`.
   4. **Read Range Workbook** (Workbook category): path `manifestPath`, sheet `"Applications"`, Add headers ✔ → `dt`.
   5. **For Each Row in Data Table** `dt` (the current row is `row`, the index is `rowIndex`):
      * **Assign** `appId` (String) = `row["ApplicationId"]?.ToString().Trim() ?? ""`.
      * **If** `string.IsNullOrEmpty(appId)`: **Log Message** Warn `"Row " + (rowIndex + 2) + " skipped: no ApplicationId"`, **Assign** `skipped++`, then **Continue**.
      * **Assign** `itemData` = `dt.Columns.Cast<DataColumn>().ToDictionary(c => c.ColumnName, c => (object)(row[c]?.ToString() ?? ""))`
      * **Assign** `itemData["ManifestSha256"]` = `sha`, and **Assign** `itemData["ManifestRow"]` = `(rowIndex + 2).ToString()`.
      * **Try Catch**:
        * Try: **Add Queue Item**: QueueName `"MapleLoan_Intake"`, Folder path `"MapleLoan"`, Reference `appId`, **ItemCollection** `itemData`, Priority Normal. Then **Assign** `queued++`.
        * Catch `Exception ex`: **If** `ex.Message.IndexOf("duplicate", StringComparison.OrdinalIgnoreCase) >= 0 || ex.Message.IndexOf("unique", StringComparison.OrdinalIgnoreCase) >= 0` → **Log Message** Warn `"Duplicate reference " + appId + " skipped"`, then `duplicates++`. **Else** → **Rethrow**.
   6. **Log Message** Info: `$"Dispatcher done: queued={queued} skipped={skipped} duplicates={duplicates}"`.
4. Run it in Studio (**Debug File**). **✔ Check:** the MapleLoan_Intake queue has **23 New items**, and the log shows 1 skipped row and 1 duplicate. Run it again: **0 queued, 23 duplicates**. That is idempotency proven.
5. Publish to the folder (Orchestrator Tenant Processes Feed) → Folder → **Automations → Processes → Add process** `MapleLoan.Dispatcher`.

> The Dispatcher keeps every value as a string on purpose. Queue items are JSON, and the Performer's validation turns `"$120,000.00"` or `""` into a decimal or a clear business error, in one place.

Commit on a branch, open a PR, wait for green CI and merge. **Close MRPA-4, MRPA-5.**

---

## Day 2: Performer (REFramework) (about 6 h) · MRPA-6, 7, 8 · Read A6–A10

### 2.1 Create it
**New → Robotic Enterprise Framework** (Templates), `MapleLoan.Performer`, in `uipath\`, C#. **Manage Packages → Libraries**: add **MapleLoan.Common 1.0.0** from the tenant feed. Add `UiPath.PDF.Activities` and `UiPath.WebAPI.Activities`. **✔ Check:** the Activities panel shows a **MapleLoan.Common** category with your workflows as activities.

### 2.2 Config.xlsx
Open `Data\Config.xlsx` and `uipath\config\Config_Additions.xlsx` side by side. On each sheet, **change** the rows marked CHANGE and **add** the rows marked ADD. Don't delete any template rows.

### 2.3 Initialization
**`Framework\InitAllApplications.xaml`** (it has the argument `in_Config`):
1. **Get Credential**: AssetName `in_Config["MapleDesk_CredentialName"].ToString()`, Folder `in_Config["OrchestratorQueueFolder"].ToString()` → `deskUser` (String), `deskPassword` (SecureString).
2. Invoke the library's **Desk_Login** activity with `in_Config["DeskUrl"].ToString()`, `deskUser` and `deskPassword`.
3. **Get Credential** `in_Config["MapleApi_CredentialName"].ToString()` → `apiUser`, `apiKey` (SecureString), then **Assign** `in_Config["MapleApiKey"] = apiKey`. The key lives only in memory, as a SecureString.
4. **Log Message** Info "Loan Desk login OK; API credential loaded" (no values!).

**`Framework\KillAllProcesses.xaml`**: **Kill Process** with ProcessName = `in_Config["BrowserProcessName"].ToString()`.
**`Framework\CloseAllApplications.xaml`**: **Use Application/Browser** (attach, Open = Never) → **Click** `lnkLogout`, with **ContinueOnError** = True. Recovery must never fail because the app is already gone.

### 2.4 Process.xaml: the business logic
Variables, all scoped to Process.xaml: `appId`, `custId`, `businessName`, `purpose`, `docFile`, `pdfPath`, `pdfText`, `errors`, `category`, `message`, `body`, `json`, `route`, `reason` and `confirmation` (String); `isValid` (Boolean); `amount` and `revenue` (Decimal); `term`, `status`, `ms`, `risk` and `found` (Int32); `pdfApp`, `pdfCust` (String); `pdfAmount` (Decimal); `pdfTerm` (Int32); `jCustomer`, `jApp` (JObject).

Shorthand used below: **SC("X")** means `in_TransactionItem.SpecificContent["X"]?.ToString() ?? ""`.

1. **Assign** `appId` = SC("ApplicationId"), `custId` = SC("CustomerId"), `businessName` = SC("BusinessName"), `purpose` = SC("Purpose") and `docFile` = SC("DocumentFile").
2. **Add Log Fields**: `ApplicationId` = `appId`.
3. **Validate Application** (library activity) with SC("ApplicationId"), SC("CustomerId"), SC("RequestedAmount"), SC("TermMonths") and SC("AnnualRevenue") → `isValid`, `errors`, `amount`, `term`, `revenue`.
   **If** `!isValid` → **Throw** `new BusinessRuleException("Validation failed: " + errors)`.
4. **Assign** `pdfPath` = `System.IO.Path.Combine(in_Config["DocumentsFolder"].ToString(), docFile)`.
   **If** `!System.IO.File.Exists(pdfPath)` → **Throw** `new BusinessRuleException("Application document not found: " + docFile)`.
5. **If** `bool.Parse(in_Config["UseDocumentUnderstanding"].ToString())`, the **Then** branch stays empty until Day 4. **Else**: **Read PDF Text** (`pdfPath`) → `pdfText`, then **Extract Pdf Fields** (library) → `pdfApp`, `pdfCust`, `pdfAmount`, `pdfTerm`, `found`.
6. **If** `found < 4 || pdfApp != appId || pdfCust != custId || pdfAmount != amount` → **Throw** `new BusinessRuleException($"PDF does not match manifest (pdf amount {pdfAmount:N2}, manifest {amount:N2})")`.
7. **Set Transaction Progress**: `"Validated; PDF matches"`.
8. **Call Maple Api** (library): BaseUrl `in_Config["MapleApi_BaseUrl"].ToString()`, Method `"GET"`, Path `"/api/v1/customers/" + custId`, JsonBody `""`, ApiKey `(System.Security.SecureString)in_Config["MapleApiKey"]`, Actor `in_Config["RobotActorName"].ToString()`, Timeout `int.Parse(in_Config["ApiTimeoutSeconds"].ToString())` → `status`, `body`, `ms`.
   **Classify Api Response** (library), with in_Operation `"GET customer"`. It throws for you on BUSINESS or SYSTEM.
   **Deserialize JSON** `body` → `jCustomer`.
   **If** `jCustomer["kyc_status"].ToString() != "Verified"` → **Throw** `new BusinessRuleException("Customer KYC is " + jCustomer["kyc_status"])`.
9. **Invoke Code** `BuildApplicationJson.cs` → `json`. Then **Call Maple Api** POST `/api/v1/loan-applications` with `json`, **Classify** (`"POST application"`), **Deserialize JSON** → `jApp`, and **Assign** `risk` = `(int)jApp["risk_score"]`.
   **If** `(bool)jApp["replayed"]` → **Log Message** Info "Application already in core banking (idempotent replay after retry)".
10. Add a new workflow `Workflows\RouteDecision.xaml` (Invoke Code `RouteDecision.cs`) and invoke it with `amount`, `risk`, and `Convert.ToDecimal(in_Config["ReviewAmountThreshold"])`, `Convert.ToInt32(in_Config["RiskReviewThreshold"])`, `Convert.ToInt32(in_Config["RiskDeclineThreshold"])` → `route`, `reason`.
11. **Add Log Fields**: `Route` = `route`, `RiskScore` = `risk`.
12. **Invoke Code** `BuildDecisionJson.cs` (`route`, `reason`) → `json`. Then **Call Maple Api** PATCH `"/api/v1/loan-applications/" + appId + "/decision"` and **Classify** (`"PATCH decision"`).
13. **Set Transaction Progress** `$"Core banking: {route} (risk {risk})"`.
14. **Desk_RecordDecision** (library): `in_Config["MapleApi_BaseUrl"].ToString()`, `appId`, `custId`, `amount`, `route`, `risk`, `"MapleLoan.Performer"`, `int.Parse(in_Config["DeskElementTimeoutSeconds"].ToString())` → `confirmation`.
15. **If** `route == "PendingReview" && bool.Parse(in_Config["UseActionCenter"].ToString())` → **Add Queue Item**: Queue `in_Config["ReviewQueueName"].ToString()`, Folder `in_Config["OrchestratorQueueFolder"].ToString()`, Reference `appId`, and ItemCollection:
    `new Dictionary<string, object> { {"ApplicationId", appId}, {"CustomerId", custId}, {"BusinessName", businessName}, {"Amount", amount.ToString("F2")}, {"RiskScore", risk.ToString()}, {"Reason", reason}, {"DeskConfirmation", confirmation} }`
16. **Mask PII** (library) on `$"Done {appId}: {route}, risk {risk}, desk {confirmation}, {businessName}"` → **Log Message** Info with the masked text. **Set Transaction Progress** `"Completed " + confirmation`.
17. **Remove Log Fields** `Route`, `RiskScore` (ApplicationId is overwritten by the next item).

> **Order matters.** It runs the cheap, local checks first (validation, then the file), then remote reads (customer), then writes (POST, PATCH, desk). A business exception should happen *before* anything is written anywhere.

### 2.5 Run it and verify
1. Make sure the Dispatcher has filled the queue (23 New).
2. Studio → open `Main.xaml` → **Debug**. Watch Chrome being driven.
3. **✔ Check:** in Orchestrator → Queues → MapleLoan_Intake: **14 Successful**, **9 Failed (Business)**, each with a readable reason. The MapleLoan_Review queue has **4 New** items.
4. Run **`verify.cmd`**. **✔ Check:** `23 passed, 0 failed`. If anything fails, compare with `tools\reference_bot.py` (the executable spec) and fix your workflow.
5. Dashboard: the audit trail shows `MapleLoan.Performer` as the actor on every call.

### 2.6 Recovery tests (MRPA-8)
1. `tools\reset.ps1 -Start 270001 -WipeDatabase` (stop run-api first, start it again after), then run the Dispatcher again.
2. `chaos.cmd -DeskRate 0.3`: about 30% of Loan Desk pages fail now.
3. Run the Performer. **✔ Check:** you see system exceptions with screenshots in `Exceptions_Screenshots`, the browser killed and logged in again, and Orchestrator creating **Retried** copies. At the end, every item is Successful or Failed (Business), and **no** application is duplicated in core banking or the Loan Desk (`verify.cmd`). The idempotency layers did their job.
4. `chaos.cmd -ApiRate 1` (core banking fully down), then run again. **✔ Check:** after 3 system exceptions in a row the job **stops** (MaxConsecutiveSystemExceptions). Remaining items stay New.
5. `chaos.cmd -ApiRate 0 -DeskRate 0`.

Publish the Performer and add the process to the folder. **Close MRPA-6, 7, 8.**

---

## Day 3: Operate it like production (about 4 h) · MRPA-9–12 · Read A2, A8, A13, A18

### 3.1 Triggers (MRPA-9)
Folder → **Automations → Triggers**:
* **Time trigger** `Dispatcher 07:00`: process MapleLoan.Dispatcher, *Weekly*, Mon–Fri 07:00, time zone **America/Toronto**.
* **Queue trigger** `Performer on intake`: process MapleLoan.Performer, queue MapleLoan_Intake, minimum items to start 1, max pending and running jobs 1 (2+ if you had more runtimes), with "another job for each 10 new items".
* Later today: the queue trigger for ReviewOrchestrator, and time trigger 17:00 for the Reporter.

**✔ Check:** reset to a fresh batch and start the Dispatcher with **Run now**. The Performer starts **by itself** when the items arrive. That is the multi-bot architecture, live.

### 3.2 Attended StatusLookup (MRPA-10)
1. New Process `MapleLoan.StatusLookup` (reference MapleLoan.Common).
2. **Input Dialog** "Application ID" → `appId`.
3. **Get Credential** `MapleLoan_ApiKey_Auditor` → key. **Call Maple Api** GET `/api/v1/loan-applications/` + appId.
4. **If** status 404 → **Message Box** "No application " + appId. Else **Deserialize JSON** → **Message Box**: status, risk, amount, decided_by.
5. Publish → add the process to the folder. **✔ Check:** it appears in **UiPath Assistant** → run it → look up `MPL-260003`. Pin it to the Assistant's favourites. That is attended automation management.

### 3.3 Tests and Workflow Analyzer (MRPA-11)
1. In the Performer: **Create Test Case** for `Workflows\RouteDecision.xaml`, data-driven over (120000, 20 → AutoApproved), (400000, 20 → PendingReview), (90000, 70 → PendingReview), (60000, 85 → Declined).
2. **Analyze File → Analyze Project** in each project. Fix every **Error**, and as many Warnings as you sensibly can (naming like `in_`/`out_`, empty sequences, unused variables).
3. Project Settings → **Workflow Analyzer**: enable "Enforce analyzer before publish".
4. Commit all projects. Your CI's **UiPath** job now packs them on GitHub's Windows runner. **✔ Check:** CI is green and the **uipath-packages** artifact holds 5–6 `.nupkg` files.

### 3.4 Incident drill (MRPA-12)
Play it for real, with a timer:
1. Fresh batch, Dispatcher run. **While the Performer is running**: `chaos.cmd -ApiRate 1`.
2. **Detect:** the job faults or stops, and failed items appear. Find them in Orchestrator **Monitoring → Jobs** and **Queues**, and read the logs filtered by `ApplicationId`.
3. **Assess impact:** how many items have failed, how many are still New, and is any customer half-processed? (Check the audit trail on the dashboard for each failed ID: did a POST happen?)
4. **Communicate:** write the first status update in the incident file.
5. **Resolve:** `chaos.cmd -ApiRate 0`. **Recover:** select the failed (Application) items → **Retry**, and the queue trigger restarts the Performer.
6. **Verify:** `verify.cmd`.
7. Copy `docs\incidents\INC-TEMPLATE.md` to `INC-0001.md` and complete it: timeline, impact, root cause, resolution, and prevention (an Orchestrator alert on faulted jobs, a health check of `/health` in Init, and so on).

**Close MRPA-9–12.**

---

## Day 4: Human-in-the-loop and Document Understanding (about 6 h) · MRPA-13–15 · Read A15, A16

### 4.1 ReviewOrchestrator (MRPA-13)
1. **New → Orchestration Process** (or Process, then Project Settings → **Supports Persistence = Yes**), `MapleLoan.ReviewOrchestrator`, C#. Add MapleLoan.Common and `UiPath.Persistence.Activities` (Action Center activities).
2. Main.xaml:
   1. **Get Transaction Item** from `MapleLoan_Review` → `item`. **If** `item == null` → end.
   2. Read the fields from `item.SpecificContent` (ApplicationId, BusinessName, Amount, RiskScore, Reason, DeskConfirmation).
   3. (Day 5 adds the AI agent summary here. For now, **Assign** `agentSummary = "(agent not yet connected)"`.)
   4. **Create Form Task**: Title `"Credit review " + appId`, Task catalog `MapleLoan Reviews` (create it in Action Center → Admin → Catalogs), Priority by amount. In **Form data**, add ApplicationId, BusinessName, Amount, RiskScore, Reason and AgentSummary (all **In**), plus ReviewerComment (**In/Out**). **Design form**: show the six fields read-only, add a ReviewerComment text area, and two buttons whose *action* values are **Approve** and **Decline**. Output → `task` (FormTaskData).
   5. **Wait for Form Task and Resume** with Task object = `task` → `taskAction` (String), `task` updated.
   6. *After* the resume: **Get Credential** `MapleLoan_ApiKey_Reviewer` → `reviewerKey`. **Invoke Code** BuildDecisionJson(`taskAction == "Approve" ? "Approved" : "Declined"`, the reviewer comment) → **Call Maple Api** PATCH decision with **reviewerKey**, actor `"ActionCenter:" + task.CompletedByUser?.EmailAddress` (if that property isn't available in your version, use `"ActionCenter reviewer"`) → **Classify**.
   7. **Get Credential** desk login → **Desk_Login** → **Desk_RecordDecision** with the final decision.
   8. **Set Transaction Status** Successful (Output: `Decision`, `DeskConfirmation`). Wrap steps 2–8 in a **Try Catch**: set Failed with ErrorType Business for BusinessRuleException and Application otherwise.
3. Publish → process → **Queue trigger** on MapleLoan_Review.
4. **✔ Check:** 4 tasks appear in **Action Center**. The jobs show **Suspended** in Orchestrator. Approve two and decline two: each job **Resumes**, core banking and the Loan Desk update, and the audit trail shows `reviewer` as the role. `verify.cmd` still passes.

> **Interview gold:** "I fetched the reviewer credential and opened the browser *after* the resume, because SecureString and UI objects can't be persisted. And the bot that routes loans can't approve them. The API returns 403. Segregation of duties is enforced by the system, not by convention."

### 4.2 Document Understanding (MRPA-14)
1. Automation Cloud → **Document Understanding** (or **IXP**) → **Create project** `MapleLoan Applications`. Upload 5 of the lab PDFs.
2. Define one document type, *Loan Application*, with the fields `ApplicationId`, `CustomerId`, `RequestedAmount` (number), `TermMonths` (number) and `BusinessName`. Use **generative extraction**: describe each field ("The application number, format MPL- followed by 6 digits"). Test it on the uploaded files, then **Publish** a version.
3. In the Performer: Manage Packages → `UiPath.IntelligentOCR.Activities` / `UiPath.DocumentUnderstanding.Activities` (whichever your Studio offers for modern projects). In Process.xaml's empty **Then** branch from step 5, add **Extract Document Data**: project `MapleLoan Applications`, document type *Loan Application*, file `pdfPath` → `docData`.
4. Map the fields with the typed properties Studio generates, using autocomplete on `docData.Data.` (for example `docData.Data.ApplicationId.Value` and `.Confidence`) into `pdfApp`, `pdfCust`, `pdfAmount` and `pdfTerm`, and set `found` = the number of fields with confidence ≥ 0.8.
5. Add a rule: **If** any confidence is < 0.8, **Throw** a BusinessRuleException("Low-confidence extraction - manual review"). Stretch: send it to **Validation Station** in Action Center instead (**Create Validation Action**).
6. Set `UseDocumentUnderstanding` = True in Config.xlsx and run a fresh batch. **✔ Check:** same outcomes as before, so `verify.cmd` passes, and the mismatch row is still caught.
7. Keep the regex fallback. If the DU service is unavailable, flipping one setting keeps the business running. Mention this in the SDD.

### 4.3 STRETCH: Action App (MRPA-15)
Automation Cloud → **Apps** → **New app → Action app**. Build a nicer review screen with the same fields, Approve and Decline. In the ReviewOrchestrator, replace Create Form Task with **Create App Task**, using the same wait activity. Screenshot it for the README.

**Close MRPA-13, 14 (15).**

---

## Day 5: Agentic, Reporter, CI/CD, docs (about 6 h) · MRPA-16–21 · Read A14, A17

### 5.1 AI agent: Loan Review Assistant (MRPA-16)
1. **Studio Web** → **New → Agent** → `LoanReviewAssistant`.
2. **System prompt** (paste it and adapt):
   ```
   You are a credit analyst assistant at a bank. You receive ONE small-business loan
   application that a rules engine flagged for human review. Write a neutral, factual
   summary for the human reviewer and a recommendation. You never make the decision.
   Rules: use only the input data; do not invent facts; if information is missing say so;
   never request or output personal data; keep the summary under 120 words.
   Recommendation must be one of: Approve, Decline, NeedsMoreInfo.
   ```
3. **Input arguments:** `ApplicationId`, `BusinessName`, `Amount`, `RiskScore`, `Reason`, `YearsInBusiness` (masked and minimal: no business number, email or phone). **Output arguments:** `Summary` (string), `Recommendation` (string), `KeyRisks` (array of strings).
4. **Guardrails / evaluations:** add 3 evaluation cases (a high-risk startup, a large but low-risk loan, missing revenue) with the expected recommendation, and run the evaluations.
5. **Publish** to the MapleLoan folder. It becomes a process.
6. In the ReviewOrchestrator, replace step 3 with **Run Job** (System activities): Process = `LoanReviewAssistant`, Execution mode = *Wait for completion*, input arguments mapped, output → `agentSummary = Summary + " | Recommendation: " + Recommendation`. (Some Studio versions also offer a dedicated **Run Agent** activity, which you can use instead.)
7. **✔ Check:** new review tasks show the agent's summary, and the human still clicks Approve or Decline.

> Your Community plan includes monthly credits for agent runs. If you run out, keep the design and screenshots and set agentSummary to a placeholder. The architecture is the point.

### 5.2 Maestro (MRPA-17)
Automation Cloud → **Maestro** → new **agentic process** `MapleLoan Intake`. Model it in BPMN:
`Start (timer weekdays 07:00)` → `Service task: MapleLoan.Dispatcher (RPA)` → `Service task: MapleLoan.Performer (RPA)` → `Exclusive gateway: Needs review?` → yes: `Agent task: LoanReviewAssistant` → `User task: Credit review (Action Center)` → `Service task: apply decision` → `End`; no: → `End`. Bind the tasks to your published processes and agent where the designer allows, then run a debug instance if your tenant permits. **✔ Deliverable:** a screenshot in `docs/diagrams/maestro.png`, plus a paragraph in the SDD on when you'd use Maestro (long-running, cross-system, people + agents + robots, process-level monitoring) vs a plain queue trigger.

### 5.3 Reporter (MRPA-18)
New Process `MapleLoan.Reporter`:
1. **Get Credential** `MapleLoan_ApiKey_Auditor`, then **Get Asset** `MapleLoan_ReportsFolder`.
2. `day = DateTime.UtcNow.ToString("yyyy-MM-dd")` (the API groups by UTC date).
3. **Call Maple Api** GET `/api/v1/reports/daily?date=` + day → **Deserialize JSON** → `rep`.
4. `counts = rep["by_status"].ToObject<Dictionary<string, int>>()`
5. **Invoke Code**, with **Language = VBNet**, using `BuildDailySummary.vb` (in_ReportDate = day, in_StatusCounts = counts, in_TotalAmount = `(decimal)rep["total_amount"]`, in_AverageRisk = `(decimal)rep["average_risk"]`) → `summary`, `html`.
6. **Write Text File** `html` → `Path.Combine(folder, "MapleLoan_Daily_" + day + ".html")`.
7. **Call Maple Api** GET `/api/v1/loan-applications?limit=1000` → `dtApps = Newtonsoft.Json.JsonConvert.DeserializeObject<DataTable>(body)` → **Write Range Workbook** to `MapleLoan_Daily_<day>.xlsx`.
8. **Log Message** `summary`. Publish, then add a time trigger for 17:00 on weekdays.

### 5.4 CI/CD (MRPA-19)
1. CI already analyzes and packs on every push. Open a PR that breaks a rule (for example an empty Catch) and watch the Workflow Analyzer report.
2. Deployment:
   * Orchestrator → **Admin → External Applications → Add** (confidential), with application scopes `OR.Folders`, `OR.BackgroundTasks`, `OR.Execution` and `OR.Jobs`, and assign it to the MapleLoan folder.
   * GitHub → repo **Settings → Secrets and variables → Actions**: secrets `UIPATH_APP_ID` and `UIPATH_APP_SECRET`; variables `UIPATH_ORG` and `UIPATH_TENANT`.
   * Settings → **Environments → New** `orchestrator` → add yourself as **required reviewer** (an approval gate).
   * **Actions → Deploy to Orchestrator → Run workflow**. **✔ Check:** new package versions appear in Orchestrator, deployed with no human credentials.
3. Settings → **Branches → Add rule** for `main`: require a PR and a passing **CI** check.

### 5.5 Documentation, Jira, Confluence (MRPA-20)
1. Update `docs/SDD.md` (add screenshots of Orchestrator, the queues, Action Center and Maestro), `docs/RUNBOOK.md` and `docs/TRACEABILITY.md` (tick each line).
2. Optional, but it hits the posting's keywords: create a free **Jira** Cloud site, then **Import issues from CSV** (`tools\jira\jira_import.csv`) and run a 1-week sprint board. Create a free **Confluence** space "MapleLoan RPA" and paste the SDD and runbook into it.
3. Update the README with screenshots and a 2-minute demo video link (record with the Xbox Game Bar: Win+G).

### 5.6 OPTIONAL: Power Platform / SharePoint (MRPA-21)
Only if you can get a Power Platform developer environment (try your York University account). Build a Power Automate flow that watches `output\` (via OneDrive) for the Reporter's file, and a SharePoint list "MapleLoan Exceptions". Classic **SharePoint Workflows** are being retired in favour of Power Automate, so in an interview say you know where they are going. If you can't get access, read `docs/BLUEPRISM-MAPPING.md` and be ready to compare.

### 5.7 Certification
The posting prefers a **UiPath certification**. In UiPath Academy, take the *Automation Developer Associate* learning path, which is free; this lab covers most of its topics. Then book the **UiPath Certified Professional – Automation Developer Associate** exam. Check UiPath's certification page for the current price and format.

---

# PART C: INTERVIEW PREPARATION

### The 60-second project pitch
"I built MapleLoan, a UiPath solution for small-business loan intake at a fictional bank. A Dispatcher turns the daily manifest into queue items with unique references. A REFramework Performer validates each application, checks the PDF with Document Understanding, calls the core-banking REST API, routes the loan with thresholds held in Orchestrator assets, and records it in a legacy web app through UI automation. Loans that need review go to a long-running orchestration process: an AI agent writes a summary and a human approves in Action Center. Business and system exceptions are separated, recovery is tested with fault injection, and there's a circuit breaker for outages. It uses least-privilege API keys stored as credential assets, PII masking and a full audit trail. CI runs Workflow Analyzer and packs everything with UiPath CLI, and deployment uses an external application behind an approval gate."

### Likely questions and strong answers
1. **Business vs system exception?** Use the table in A7, with an example of each from MapleLoan and what the robot and the people do in each case.
2. **Why is MaxRetryNumber 0?** Because the queue retries (Max # retries = 2). Setting both would double the retries.
3. **How do you avoid processing an item twice?** Three layers: unique queue references, an idempotent API (same payload → replay), and a desk duplicate check. Plus the check order: validate before you write anything.
4. **A robot is failing every item at 3 a.m. What do you do?** Check the circuit breaker, logs filtered by ApplicationId, queue progress and target system health. Run the incident flow: impact → communicate → fix or work around → retry Application failures → post-incident review. Mention INC-0001.
5. **How do you store credentials?** Credential assets → Get Credential → SecureString → Type Into's Secure text, or decode only inside the HTTP call. Never in Config.xlsx, logs or Git.
6. **Attended vs unattended?** StatusLookup vs the Performer. Talk about runtimes, robot accounts and triggers.
7. **Dispatcher/Performer: why?** Resilience, scale, audit and separation.
8. **Libraries: how do you version and roll out a change?** Semantic versioning, then publish, then upgrade dependencies per process and re-publish. Rollback means choosing the previous process version.
9. **Selectors keep breaking. What do you do?** Use stable attributes (ids), the Object Repository, no indexes, and anchors. Check App State instead of delays. Ask the app team for stable ids.
10. **When do you use an API instead of UI automation?** Always when a stable, supported API exists: it is faster and more reliable. UI automation is for systems without one (the Loan Desk).
11. **How do you test RPA?** Unit test cases (data-driven), component tests against a test environment, Workflow Analyzer, UAT with business users, and regression in CI.
12. **Where do AI agents fit in a bank?** Judgement on unstructured input, with guardrails, masked data and a human decision. Agents recommend, robots execute and people decide. Evaluate and monitor them.
13. **Long-running workflows: any gotchas?** Serializable variables only; get credentials after the resume; the job can resume on another robot.
14. **REFramework states?** Init, Get Transaction Data, Process, End. Explain what happens on a system exception (recovery).
15. **Blue Prism equivalents?** Work Queues ≈ queues, Business Objects ≈ library/UI workflows, Process ≈ Performer, Credential Manager ≈ Credential assets, Control Room ≈ Orchestrator.

### A STAR story to use
**S:** In my RPA lab the legacy Loan Desk randomly showed error pages and expired sessions. **T:** The robot had to finish every item with no duplicate loans. **A:** I classified those as system exceptions, added Check App State for each page outcome, let REFramework recovery kill the browser and log in again, used queue auto-retry, and made every write idempotent. Then I proved it with fault injection at 30% failure. **R:** Every item ended Successful or Failed (Business), with zero duplicates confirmed by an automated verification script, and a circuit breaker that stops the job after 3 consecutive failures during a full outage.

### Be honest about scope
Your hands-on UiPath experience comes from this lab and the projects in your portfolio. Say so plainly, then show the repo, the CI runs and the incident report. Offer to do a technical assessment or a live walkthrough.

---

# PART D: TROUBLESHOOTING

| Symptom | Fix |
|---|---|
| `setup.cmd` says Python not found | Install Python 3.12 from python.org with **Add to PATH**, then open a new terminal and re-run. |
| Robot can't reach `127.0.0.1:8000` | Start `run-api.cmd`. The robot runs on your PC, so localhost works. Cloud/serverless robots can't reach it. |
| Job stays **Pending** | One unattended runtime is busy, or the robot isn't Available. Check Monitoring → Robots and the machine assignment in the folder. |
| Unattended job fails to log in | Wrong Windows password in Robot setup, or a PIN-only account. Set a real password. |
| `BusinessRuleException` not recognised | Imports panel → add `UiPath.Core.Activities`. |
| Invoke Code compile error | Argument names and types must match the snippet's `@arg` header exactly (SecureString, Decimal, Int32). |
| Add Queue Item "duplicate reference" for everything | You re-ran the same batch. Run `tools\reset.ps1 -Start 280001 -WipeDatabase`. |
| Selectors fail after a Chrome update | Re-enable the UiPath Chrome extension (chrome://extensions). |
| Wait for Form Task never resumes | The task must be *completed* in Action Center, and the robot needs an available runtime to resume. |
| 401 from the API | The credential asset's *password* must be the key from `local\orchestrator-values.txt`. Keys change if you delete `api\.env`. |
| CI `uipath` job fails on pack | Read the step log. Usually a missing package dependency; commit `project.json` changes from Studio. |
