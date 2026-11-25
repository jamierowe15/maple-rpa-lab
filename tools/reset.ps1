<#
.SYNOPSIS  Starts a fresh batch: new application IDs, empty mock-bank database.
.DESCRIPTION
    Orchestrator queues enforce unique references, so the same manifest can only be
    processed once (that is the point). To run the lab again, generate a new batch
    with different IDs. Stop run-api.cmd first if you also want to wipe the database.
.EXAMPLE   powershell -ExecutionPolicy Bypass -File tools\reset.ps1 -Start 270001 -WipeDatabase
#>
param([int]$Start = 270001, [switch]$WipeDatabase)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
if ($WipeDatabase) {
    $db = Join-Path $root "api\data\maple.db"
    if (Test-Path $db) { Remove-Item $db; Write-Host "Deleted $db (restart run-api.cmd)" }
}
& $py (Join-Path $root "tools\testdata\generate_test_data.py") --start $Start
Write-Host "New batch starts at MPL-$Start. The answer key in input\expected_outcomes.csv was regenerated too."
