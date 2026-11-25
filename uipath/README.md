# UiPath projects

Create each Studio project **in this folder** (Studio → New → Location: `...\maple-rpa-lab\uipath`), so Git and CI pick them up:

| Folder | Studio template | Day |
|---|---|---|
| `MapleLoan.Common` | Library (Windows, C#) | 1 |
| `MapleLoan.Dispatcher` | Process | 1 |
| `MapleLoan.Performer` | Robotic Enterprise Framework | 2 |
| `MapleLoan.StatusLookup` | Process (attended) | 3 |
| `MapleLoan.ReviewOrchestrator` | Orchestration Process (Supports Persistence) | 4 |
| `MapleLoan.Reporter` | Process | 5 |

* `snippets/` holds the code you paste into **Invoke Code** activities. The `@arg` header lists the exact arguments to create. CI compiles and tests every snippet (`tools/snippet-tests`).
* `config/Config_Additions.xlsx` holds the rows to add to the Performer's `Data/Config.xlsx`.
* Commit `project.json`, `*.xaml`, `.objects/`, `.settings/`, `.screenshots/`, `Data/` and `Tests/`. Never commit `.local/`.
