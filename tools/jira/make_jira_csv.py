"""backlog.json -> jira_import.csv (Jira Cloud: Projects > Import issues from CSV).
Map columns: Summary, Issue Type, Description, Story Points, Labels, Epic Name/Parent as you prefer."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
items = json.loads((HERE / "backlog.json").read_text(encoding="utf-8"))
with open(HERE / "jira_import.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Summary", "Issue Type", "Description", "Story Points", "Labels", "Labels", "Epic"])
    for i in items:
        desc = i["story"] + "\n\nAcceptance criteria:\n" + "\n".join("* " + a for a in i["ac"])
        w.writerow([f"{i['key']} {i['title']}", "Story", desc, i["points"], f"day-{i['day']}", "maple-rpa", i["epic"]])
print(f"Wrote {HERE / 'jira_import.csv'} ({len(items)} stories, {sum(i['points'] for i in items)} points)")
