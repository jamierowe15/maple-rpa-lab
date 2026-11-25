# Concept Map: UiPath ↔ Blue Prism ↔ Power Automate

You built everything in UiPath. This table lets you answer "Have you used Blue Prism / Power Automate?" honestly: "Not hands-on, but I know how the concepts map."

| Concept (what you built) | UiPath | Blue Prism | Power Automate / Power Platform |
|---|---|---|---|
| Control room | Orchestrator | Control Room | Power Automate portal / machine management |
| Development tool | Studio | Process Studio + Object Studio | Power Automate Desktop designer; cloud flow designer |
| Reusable app interaction | Library + Object Repository | **Business Object** (Application Modeller) | Desktop flow subflows; UI elements collection |
| Business logic | Process (Performer) | **Process** | Desktop / cloud flow |
| Work list | Queue + queue items | **Work Queue** + work items | Dataverse table / Process queue (work queues in Power Automate) |
| Unique key | Reference | Item Key | Primary key / alternate key |
| Retries | Queue Max # retries | Work queue retry / exception handling in process | Retry policy on actions |
| Business vs system exception | BusinessRuleException vs Exception | Business Exception vs System Exception (same idea!) | Run-after configuration / scopes |
| Configuration | Assets | Environment Variables | Environment variables |
| Secrets | Credential assets | **Credential Manager** | Azure Key Vault / connection references |
| Robots | Attended / Unattended robots | Digital Workers (Runtime Resources) | Attended / unattended desktop flows |
| Scheduling | Time / queue triggers | Scheduler | Recurrence / event triggers |
| Framework template | REFramework | Blue Prism template / "Work Queue" design pattern | Starter templates |
| Human-in-the-loop | Action Center | Blue Prism Interact / Hub | Approvals connector; Power Apps |
| Document AI | Document Understanding | Decipher IDP | AI Builder document processing |
| Low-code apps | UiPath Apps / Action apps | Hub / Interact forms | **Power Apps** |
| Agents / orchestration | Agent Builder, Maestro | SS&C Blue Prism AI / Next Gen | Copilot Studio agents |
| Release management | Packages, versions, UiPath CLI | Release Manager (.bprelease) | Solutions + pipelines (ALM) |

**SharePoint Workflows.** Classic SharePoint 2010/2013 workflows are being retired in favour of **Power Automate** flows. A modern equivalent of MRPA-21 is a Power Automate flow triggered by "When an item is created" on a SharePoint list, or a Power App over that list. Robots can write to SharePoint through Microsoft 365 activities or the Graph API.
