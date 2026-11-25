<#
.SYNOPSIS
    One-command setup for the MapleLoan UiPath RPA lab (Windows 10/11).

.DESCRIPTION
    1. Installs Git, Python 3.12, GitHub CLI and the .NET 8 SDK with winget (if missing)
    2. Creates a Python virtual environment and installs the mock bank's packages
    3. Generates random API keys and a Loan Desk password into api\.env (never committed)
    4. Generates the test manifest, 22 PDF loan applications and the answer key
    5. Runs every automated test (API, Loan Desk, C# and VB.NET Invoke Code snippets)
    6. Writes local\orchestrator-values.txt: every Orchestrator asset/queue to create, with values
    7. Creates the GitHub repo, pushes, and opens the backlog as GitHub Issues (labels + milestone)
    8. Starts the mock bank and opens the API docs, the Loan Desk and the Ops dashboard

    Safe to re-run: it skips anything already done.

.EXAMPLE
    .\setup.cmd
    .\setup.cmd -SkipGitHub
    .\setup.cmd -ProvisionOrchestrator      # also creates queues + assets through the Orchestrator API
#>
[CmdletBinding()]
param(
    [switch]$SkipInstall,
    [switch]$SkipGitHub,
    [switch]$SkipTests,
    [switch]$NoStart,
    [switch]$ProvisionOrchestrator,
    [string]$RepoName = "maple-rpa-lab"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Step([string]$n, [string]$msg) { Write-Host ""; Write-Host "[$n] $msg" -ForegroundColor Cyan }
function Ok([string]$msg)   { Write-Host "    OK  $msg" -ForegroundColor Green }
function Warn([string]$msg) { Write-Host "    !!  $msg" -ForegroundColor Yellow }
function Have([string]$cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
function Invoke-Checked([string]$what, [scriptblock]$block) {
    & $block
    if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)" }
}
# Runs a native command whose stderr we want to ignore; returns its exit code.
# (Windows PowerShell 5.1 turns redirected stderr into errors when ErrorActionPreference = Stop.)
function Quiet([scriptblock]$block) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { & $block 2>$null | Out-Null } finally { $ErrorActionPreference = $old }
    return $LASTEXITCODE
}
function New-Secret([int]$bytes = 24) {
    $b = New-Object byte[] $bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    return ([Convert]::ToBase64String($b)).Replace("+", "A").Replace("/", "B").Replace("=", "")
}

Write-Host "==============================================================" -ForegroundColor DarkCyan
Write-Host "  MapleLoan RPA lab setup  (UiPath REFramework + mock bank)" -ForegroundColor DarkCyan
Write-Host "==============================================================" -ForegroundColor DarkCyan

# ---------------------------------------------------------------- 1. prerequisites
Step "1/8" "Prerequisites"
$tools = @(
    @{ Cmd = "git";    Id = "Git.Git";                Name = "Git" },
    @{ Cmd = "gh";     Id = "GitHub.cli";             Name = "GitHub CLI" },
    @{ Cmd = "dotnet"; Id = "Microsoft.DotNet.SDK.8"; Name = ".NET 8 SDK" }
)
foreach ($t in $tools) {
    if (Have $t.Cmd) { Ok "$($t.Name) found"; continue }
    if ($SkipInstall) { Warn "$($t.Name) missing (skipped install)"; continue }
    if (-not (Have "winget")) { Warn "$($t.Name) missing and winget is not available - install it manually"; continue }
    Write-Host "    ..  installing $($t.Name) with winget"
    winget install --id $t.Id -e --silent --accept-source-agreements --accept-package-agreements | Out-Host
    Refresh-Path
    if (Have $t.Cmd) { Ok "$($t.Name) installed" } else { Warn "$($t.Name) installed - you may need to open a new terminal" }
}

function Find-Python {
    foreach ($candidate in @(@("py", "-3.12"), @("py", "-3"), @("python"))) {
        try {
            $exe = $candidate[0]
            $extra = @($candidate | Select-Object -Skip 1)
            $v = & $exe @extra --version 2>&1
            if ("$v" -match "Python 3\.(1[0-9])") { return , $candidate }
        } catch { }
    }
    return $null
}
$py = Find-Python
if (-not $py -and -not $SkipInstall -and (Have "winget")) {
    Write-Host "    ..  installing Python 3.12 with winget"
    winget install --id Python.Python.3.12 -e --silent --accept-source-agreements --accept-package-agreements | Out-Host
    Refresh-Path
    $py = Find-Python
}
if (-not $py) { throw "Python 3.10+ is required. Install it from https://www.python.org/downloads/ (tick 'Add to PATH') and re-run." }
$PyExe = $py[0]
$PyArgs = @($py | Select-Object -Skip 1)
Ok ("Python: " + (& $PyExe @PyArgs --version))

# ---------------------------------------------------------------- 2. venv
Step "2/8" "Python virtual environment"
$VPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $VPy)) {
    Invoke-Checked "venv" { & $PyExe @PyArgs -m venv .venv }
}
Invoke-Checked "pip upgrade" { & $VPy -m pip install --quiet --upgrade pip }
Invoke-Checked "pip install" { & $VPy -m pip install --quiet -r api\requirements.txt }
Ok "packages installed in .venv"

# ---------------------------------------------------------------- 3. secrets
Step "3/8" "Secrets (api\.env - git-ignored)"
$EnvFile = Join-Path $Root "api\.env"
if (-not (Test-Path $EnvFile)) {
    $lines = @(
        "# Generated by setup.ps1 on $(Get-Date -Format s). NEVER commit this file.",
        "MAPLE_BOT_KEY=$(New-Secret)",
        "MAPLE_REVIEWER_KEY=$(New-Secret)",
        "MAPLE_AUDITOR_KEY=$(New-Secret)",
        "MAPLE_ADMIN_KEY=$(New-Secret)",
        "MAPLE_DESK_USER=maplebot",
        "MAPLE_DESK_PASSWORD=$(New-Secret 12)",
        "MAPLE_DESK_SESSION_MINUTES=15",
        "MAPLE_CHAOS_RATE=0",
        "MAPLE_DESK_CHAOS_RATE=0",
        "MAPLE_CHAOS_LATENCY_MS=0"
    )
    [System.IO.File]::WriteAllText($EnvFile, ($lines -join "`r`n") + "`r`n", $Utf8NoBom)
    Ok "created api\.env with random keys"
} else {
    Ok "api\.env already exists (kept)"
}
$envValues = @{}
Get-Content $EnvFile | Where-Object { $_ -match "^\s*([A-Z_]+)\s*=\s*(.*)$" } | ForEach-Object {
    $null = $_ -match "^\s*([A-Z_]+)\s*=\s*(.*)$"; $envValues[$Matches[1]] = $Matches[2].Trim()
}

# ---------------------------------------------------------------- 4. data
Step "4/8" "Test data, Config additions, Jira backlog"
if (-not (Test-Path "input\Daily_Loan_Manifest.xlsx")) {
    Invoke-Checked "test data" { & $VPy tools\testdata\generate_test_data.py }
} else { Ok "input\Daily_Loan_Manifest.xlsx exists (kept - use tools\reset.ps1 for a fresh batch)" }
Invoke-Checked "config additions" { & $VPy tools\build_config_additions.py }
Invoke-Checked "jira csv" { & $VPy tools\jira\make_jira_csv.py }
New-Item -ItemType Directory -Force -Path output | Out-Null

# ---------------------------------------------------------------- 5. tests
Step "5/8" "Automated tests"
if ($SkipTests) { Warn "skipped" } else {
    Push-Location api
    try { Invoke-Checked "pytest" { & $VPy -m pytest -q } } finally { Pop-Location }
    Ok "API + Loan Desk tests passed"
    if (Have "dotnet") {
        try {
            Invoke-Checked "harness" { & $VPy tools\snippet-tests\build_harness.py }
            Invoke-Checked "C# snippet tests" { dotnet run --project tools\snippet-tests\gen\cs\SnippetTests.csproj }
            Invoke-Checked "VB snippet tests" { dotnet run --project tools\snippet-tests\gen\vb\SnippetTestsVb.vbproj }
            Ok "Invoke Code snippets compile and pass (C# + VB.NET)"
        } catch {
            Warn "snippet tests did not run here ($($_.Exception.Message)). Is the .NET 8 SDK (not just the runtime) installed? CI still runs them."
        }
    } else { Warn "dotnet not found - snippet tests skipped (CI still runs them)" }
}

# ---------------------------------------------------------------- 6. orchestrator values
Step "6/8" "Orchestrator values (local\orchestrator-values.txt - git-ignored)"
New-Item -ItemType Directory -Force -Path local | Out-Null
$docs = (Resolve-Path "input\documents").Path
$manifest = (Resolve-Path "input\Daily_Loan_Manifest.xlsx").Path
$reports = (Resolve-Path "output").Path
$assets = @(
    @{ Name = "MapleLoan_ApiBaseUrl";            Type = "Text";       Value = "http://127.0.0.1:8000" },
    @{ Name = "MapleLoan_DeskUrl";               Type = "Text";       Value = "http://127.0.0.1:8000/desk/login" },
    @{ Name = "MapleLoan_ManifestPath";          Type = "Text";       Value = $manifest },
    @{ Name = "MapleLoan_DocumentsFolder";       Type = "Text";       Value = $docs },
    @{ Name = "MapleLoan_ReportsFolder";         Type = "Text";       Value = $reports },
    @{ Name = "MapleLoan_ReviewAmountThreshold"; Type = "Integer";    Value = "250000" },
    @{ Name = "MapleLoan_RiskReviewThreshold";   Type = "Integer";    Value = "60" },
    @{ Name = "MapleLoan_RiskDeclineThreshold";  Type = "Integer";    Value = "85" },
    @{ Name = "MapleLoan_UseActionCenter";       Type = "Bool";       Value = "True" },
    @{ Name = "MapleLoan_ApiKey_Bot";            Type = "Credential"; User = "bot";      Value = $envValues["MAPLE_BOT_KEY"] },
    @{ Name = "MapleLoan_ApiKey_Reviewer";       Type = "Credential"; User = "reviewer"; Value = $envValues["MAPLE_REVIEWER_KEY"] },
    @{ Name = "MapleLoan_ApiKey_Auditor";        Type = "Credential"; User = "auditor";  Value = $envValues["MAPLE_AUDITOR_KEY"] },
    @{ Name = "MapleLoan_DeskLogin";             Type = "Credential"; User = $envValues["MAPLE_DESK_USER"]; Value = $envValues["MAPLE_DESK_PASSWORD"] }
)
$out = New-Object System.Text.StringBuilder
[void]$out.AppendLine("MapleLoan - values to enter in Orchestrator (folder: MapleLoan). KEEP PRIVATE - contains secrets.")
[void]$out.AppendLine("Generated $(Get-Date -Format s)")
[void]$out.AppendLine("")
[void]$out.AppendLine("QUEUES  (Enforce unique references = Yes, Auto retry = Yes, Max # retries = 2)")
[void]$out.AppendLine("  MapleLoan_Intake   - one item per manifest row, worked by MapleLoan.Performer")
[void]$out.AppendLine("  MapleLoan_Review   - applications needing human review, worked by MapleLoan.ReviewOrchestrator")
[void]$out.AppendLine("")
[void]$out.AppendLine("ASSETS")
foreach ($a in $assets) {
    if ($a.Type -eq "Credential") {
        [void]$out.AppendLine(("  {0,-34} {1,-10} username: {2}   password: {3}" -f $a.Name, $a.Type, $a.User, $a.Value))
    } else {
        [void]$out.AppendLine(("  {0,-34} {1,-10} {2}" -f $a.Name, $a.Type, $a.Value))
    }
}
[void]$out.AppendLine("")
[void]$out.AppendLine("LOAN DESK LOGIN (for testing by hand): user $($envValues['MAPLE_DESK_USER'])  password $($envValues['MAPLE_DESK_PASSWORD'])")
[void]$out.AppendLine("DASHBOARD auditor key: $($envValues['MAPLE_AUDITOR_KEY'])")
[System.IO.File]::WriteAllText((Join-Path $Root "local\orchestrator-values.txt"), $out.ToString(), $Utf8NoBom)
[System.IO.File]::WriteAllText((Join-Path $Root "local\orchestrator-assets.json"), (ConvertTo-Json $assets -Depth 3), $Utf8NoBom)
Ok "wrote local\orchestrator-values.txt"

# ---------------------------------------------------------------- 7. git + GitHub
Step "7/8" "Git and GitHub"
if ($SkipGitHub -or -not (Have "git")) { Warn "skipped" } else {
    if (-not (Test-Path ".git")) {
        Invoke-Checked "git init" { git init -b main | Out-Null }
    }
    if ((Quiet { git config user.name }) -ne 0) { git config user.name "Jamie Rowe" }
    if ((Quiet { git config user.email }) -ne 0) { git config user.email "jamierowe15@gmail.com" }
    git add -A
    if ((Quiet { git diff --cached --quiet }) -ne 0) {
        Invoke-Checked "git commit" { git commit -q -m "MapleLoan RPA lab: mock bank, test data, snippets, CI and docs" }
        Ok "committed"
    } else { Ok "nothing new to commit" }

    if (Have "gh") {
        if ((Quiet { gh auth status }) -ne 0) { Write-Host "    ..  sign in to GitHub (browser will open)"; gh auth login --web --git-protocol https }
        $owner = (gh api user --jq .login).Trim()
        if ((Quiet { gh repo view "$owner/$RepoName" }) -ne 0) {
            Invoke-Checked "gh repo create" {
                gh repo create $RepoName --public --source . --remote origin --push `
                    --description "UiPath REFramework lab: Dispatcher/Performer bots, Orchestrator queues & assets, Action Center, Document Understanding, AI agent, CI/CD (fictional bank data)"
            }
            Ok "created github.com/$owner/$RepoName"
        } else {
            if ((Quiet { git remote get-url origin }) -ne 0) { git remote add origin "https://github.com/$owner/$RepoName.git" }
            Invoke-Checked "git push" { git push -u origin main }
            Ok "pushed to github.com/$owner/$RepoName"
        }

        $marker = "local\.issues-created"
        if (-not (Test-Path $marker)) {
            Write-Host "    ..  creating labels, milestone and backlog issues"
            $labels = @{ "day-0" = "BFD4F2"; "day-1" = "C5DEF5"; "day-2" = "BFDADC"; "day-3" = "D4C5F9";
                         "day-4" = "F9D0C4"; "day-5" = "FEF2C0"; "sp-2" = "EDEDED"; "sp-3" = "EDEDED";
                         "sp-5" = "EDEDED"; "sp-8" = "EDEDED"; "stretch" = "FBCA04" }
            foreach ($k in $labels.Keys) { gh label create $k --color $labels[$k] --force -R "$owner/$RepoName" | Out-Null }
            $null = Quiet { gh api "repos/$owner/$RepoName/milestones" -f title="v1.0 MapleLoan" -f description="All 5 lab days complete" }
            $backlog = Get-Content "tools\jira\backlog.json" -Raw | ConvertFrom-Json
            foreach ($i in $backlog) {
                $body = "**Story:** $($i.story)`n`n**Epic:** $($i.epic)   **Story points:** $($i.points)   **Lab day:** $($i.day)`n`n**Acceptance criteria**`n"
                foreach ($c in $i.ac) { $body += "- [ ] $c`n" }
                $body += "`nSee docs/LECTURE.md, Day $($i.day)."
                $tmp = New-TemporaryFile
                [System.IO.File]::WriteAllText($tmp.FullName, $body, $Utf8NoBom)
                $lbl = "day-$($i.day),sp-$($i.points)"
                if ($i.title -match "STRETCH|OPTIONAL") { $lbl += ",stretch" }
                gh issue create -R "$owner/$RepoName" --title "$($i.key) $($i.title)" --body-file $tmp.FullName --label $lbl --milestone "v1.0 MapleLoan" | Out-Null
                Remove-Item $tmp.FullName
                Write-Host "       + $($i.key) $($i.title)"
            }
            New-Item -ItemType File -Force -Path $marker | Out-Null
            Ok "backlog created as GitHub Issues"
        } else { Ok "backlog issues already created" }
    } else { Warn "GitHub CLI not found - repo not created" }
}

# ---------------------------------------------------------------- 8. start
Step "8/8" "Start the mock bank"
if ($NoStart) { Warn "skipped (run run-api.cmd when you are ready)" } else {
    Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "`"$Root\run-api.cmd`"" -WorkingDirectory $Root
    $up = $false
    for ($n = 0; $n -lt 30; $n++) {
        Start-Sleep -Seconds 1
        try { $h = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 2; if ($h.status -eq "ok") { $up = $true; break } } catch { }
    }
    if ($up) {
        Ok "Maple Core Banking is running on http://127.0.0.1:8000"
        Start-Process "http://127.0.0.1:8000/docs"
        Start-Process "http://127.0.0.1:8000/desk/login"
        Start-Process "http://127.0.0.1:8000/dashboard"
    } else { Warn "API did not answer on port 8000 - check the run-api window" }
}

if ($ProvisionOrchestrator) {
    Step "+" "Provisioning Orchestrator through its API"
    & (Join-Path $Root "tools\orchestrator\Provision-Orchestrator.ps1")
}

Write-Host ""
Write-Host "Done. Next:" -ForegroundColor Green
Write-Host "  1. Open docs\LECTURE.md and start at Day 0, step 0.3 (UiPath Studio + Orchestrator)."
Write-Host "  2. Your asset values and secrets are in local\orchestrator-values.txt (never commit it)."
Write-Host "  3. After a robot run:  verify.cmd   - compares the results with the answer key."
