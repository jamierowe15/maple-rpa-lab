"""Writes uipath/config/Config_Additions.xlsx: the rows to ADD (or change) in the
Performer's Data/Config.xlsx. Same three sheets and columns as the REFramework
template, so you can copy rows straight across. Do not replace the template's
Config.xlsx with this file - the template's own rows must stay.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "uipath" / "config" / "Config_Additions.xlsx"

SETTINGS = [
    ("OrchestratorQueueName", "MapleLoan_Intake", "CHANGE existing row. Queue the Performer works from."),
    ("OrchestratorQueueFolder", "MapleLoan", "CHANGE existing row. Orchestrator folder that holds the queue."),
    ("logF_BusinessProcessName", "MapleLoan", "CHANGE existing row. Groups all MapleLoan logs together."),
    ("ReviewQueueName", "MapleLoan_Review", "ADD. Queue the ReviewOrchestrator works from (human review)."),
    ("MapleApi_CredentialName", "MapleLoan_ApiKey_Bot", "ADD. Credential asset holding the bot API key (password field)."),
    ("MapleDesk_CredentialName", "MapleLoan_DeskLogin", "ADD. Credential asset holding the Loan Desk user/password."),
    ("RobotActorName", "MapleLoan.Performer", "ADD. Sent as X-Actor so the API audit trail shows which bot acted."),
    ("UseDocumentUnderstanding", "False", "ADD. True = extract PDF fields with Document Understanding; False = Read PDF Text + regex."),
    ("BrowserProcessName", "chrome", "ADD. Process KillAllProcesses closes during recovery (use a browser you don't use personally)."),
]
CONSTANTS = [
    ("MaxRetryNumber", "0", "CHANGE existing row to 0. With Orchestrator queues, retries are set on the QUEUE (Max # retries = 2)."),
    ("MaxConsecutiveSystemExceptions", "3", "CHANGE existing row. Circuit breaker: stop the job after 3 system exceptions in a row."),
    ("ApiTimeoutSeconds", "20", "ADD. HTTP timeout for Maple Core Banking calls."),
    ("DeskElementTimeoutSeconds", "10", "ADD. How long UI activities wait for Loan Desk elements."),
]
ASSETS = [
    ("MapleApi_BaseUrl", "MapleLoan_ApiBaseUrl", "MapleLoan", "Text asset, e.g. http://127.0.0.1:8000"),
    ("DeskUrl", "MapleLoan_DeskUrl", "MapleLoan", "Text asset, e.g. http://127.0.0.1:8000/desk/login"),
    ("DocumentsFolder", "MapleLoan_DocumentsFolder", "MapleLoan", "Text asset: full path to input\\documents"),
    ("ReviewAmountThreshold", "MapleLoan_ReviewAmountThreshold", "MapleLoan", "Integer asset: 250000"),
    ("RiskReviewThreshold", "MapleLoan_RiskReviewThreshold", "MapleLoan", "Integer asset: 60"),
    ("RiskDeclineThreshold", "MapleLoan_RiskDeclineThreshold", "MapleLoan", "Integer asset: 85"),
    ("UseActionCenter", "MapleLoan_UseActionCenter", "MapleLoan", "Bool asset: True"),
]


def sheet(wb, title, header, rows):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")
    for r in rows:
        ws.append(list(r))
    for col, w in zip("ABCD", [30, 34, 26, 90]):
        ws.column_dimensions[col].width = w


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    sheet(wb, "Settings", ["Name", "Value", "Description"], SETTINGS)
    sheet(wb, "Constants", ["Name", "Value", "Description"], CONSTANTS)
    sheet(wb, "Assets", ["Name", "Asset", "OrchestratorAssetFolder", "Description"], ASSETS)
    wb.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
