<#
.SYNOPSIS
    OPTIONAL: creates the MapleLoan queues and assets through the Orchestrator API
    instead of clicking through the web UI. Idempotent: existing items are skipped.

.DESCRIPTION
    Before running:
      1. Create the folder "MapleLoan" in Orchestrator by hand (Tenant > Folders).
      2. Admin > External Applications > Add application > Confidential application.
         Add APPLICATION scopes for Orchestrator API Access:
           OR.Folders.Read  OR.Assets  OR.Queues
         Copy the App ID and App Secret.
      3. Assign the external application to the MapleLoan folder
         (Folder > Assign account/group > choose the app > role: Automation User / Folder Administrator).
    The script reads asset values from local\orchestrator-assets.json (written by setup.ps1).

    The manual click-path in docs/LECTURE.md (Day 0) does the same thing. Doing it
    by hand once is worth it: you need to know the UI for the interview.

.EXAMPLE
    .\tools\orchestrator\Provision-Orchestrator.ps1 -Organization myorg -Tenant DefaultTenant
#>
param(
    [string]$Organization = $(Read-Host "Automation Cloud organization name (from the URL: cloud.uipath.com/<org>/<tenant>)"),
    [string]$Tenant = $(Read-Host "Tenant name (usually DefaultTenant)"),
    [string]$Folder = "MapleLoan",
    [string]$AppId = $(Read-Host "External application App ID"),
    [System.Security.SecureString]$AppSecret = $(Read-Host "External application App Secret" -AsSecureString),
    [string]$CloudUrl = "https://cloud.uipath.com"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$secret = (New-Object System.Net.NetworkCredential("", $AppSecret)).Password

Write-Host "Requesting access token..."
$token = Invoke-RestMethod -Method Post -Uri "$CloudUrl/identity_/connect/token" -ContentType "application/x-www-form-urlencoded" -Body @{
    grant_type = "client_credentials"; client_id = $AppId; client_secret = $secret; scope = "OR.Folders.Read OR.Assets OR.Queues"
}
$base = "$CloudUrl/$Organization/$Tenant/orchestrator_"
$headers = @{ Authorization = "Bearer $($token.access_token)" }

function OData([string]$path, [string]$filter) {
    $uri = "$base/odata/$path" + "?`$filter=" + [uri]::EscapeDataString($filter)
    return (Invoke-RestMethod -Uri $uri -Headers $script:headers).value
}

$f = OData "Folders" "DisplayName eq '$Folder'"
if (-not $f) { throw "Folder '$Folder' not found or the external app has no access to it. Create/assign it first." }
$headers["X-UIPATH-OrganizationUnitId"] = "$($f[0].Id)"
Write-Host "Folder $Folder -> id $($f[0].Id)" -ForegroundColor Green

foreach ($q in @(
        @{ Name = "MapleLoan_Intake"; Description = "One item per manifest row. Worked by MapleLoan.Performer." },
        @{ Name = "MapleLoan_Review"; Description = "Applications needing human review. Worked by MapleLoan.ReviewOrchestrator." })) {
    if (OData "QueueDefinitions" "Name eq '$($q.Name)'") { Write-Host "  queue $($q.Name) exists - skipped"; continue }
    $body = @{ Name = $q.Name; Description = $q.Description; MaxNumberOfRetries = 2;
               AcceptAutomaticallyRetry = $true; EnforceUniqueReference = $true } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Uri "$base/odata/QueueDefinitions" -Headers $headers -ContentType "application/json" -Body $body | Out-Null
    Write-Host "  + queue $($q.Name)" -ForegroundColor Green
}

$assets = Get-Content (Join-Path $root "local\orchestrator-assets.json") -Raw | ConvertFrom-Json
foreach ($a in $assets) {
    if (OData "Assets" "Name eq '$($a.Name)'") { Write-Host "  asset $($a.Name) exists - skipped"; continue }
    $body = @{ Name = $a.Name; ValueScope = "Global"; ValueType = $a.Type }
    switch ($a.Type) {
        "Text"       { $body.StringValue = $a.Value }
        "Integer"    { $body.IntValue = [int]$a.Value }
        "Bool"       { $body.BoolValue = [bool]::Parse($a.Value) }
        "Credential" { $body.CredentialUsername = $a.User; $body.CredentialPassword = $a.Value }
    }
    Invoke-RestMethod -Method Post -Uri "$base/odata/Assets" -Headers $headers -ContentType "application/json" -Body ($body | ConvertTo-Json) | Out-Null
    Write-Host "  + asset $($a.Name) ($($a.Type))" -ForegroundColor Green
}
Write-Host "Done. Check Orchestrator > MapleLoan > Queues and Assets." -ForegroundColor Green
