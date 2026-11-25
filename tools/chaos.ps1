<#
.SYNOPSIS  Turns failures on/off in the running mock bank (for recovery tests and the incident drill).
.EXAMPLE   .\chaos.cmd -ApiRate 1            # every /api/v1 call returns 503
.EXAMPLE   .\chaos.cmd -DeskRate 0.3         # 30% of Loan Desk pages show a system error
.EXAMPLE   .\chaos.cmd -LatencyMs 25000      # slower than the robot's 20 s timeout
.EXAMPLE   .\chaos.cmd -ApiRate 0 -DeskRate 0 -LatencyMs 0
#>
param([double]$ApiRate = -1, [double]$DeskRate = -1, [int]$LatencyMs = -1, [string]$BaseUrl = "http://127.0.0.1:8000")
$ErrorActionPreference = "Stop"
$envFile = Join-Path (Split-Path -Parent $PSScriptRoot) "api\.env"
$admin = (Get-Content $envFile | Where-Object { $_ -like "MAPLE_ADMIN_KEY=*" }) -replace "^MAPLE_ADMIN_KEY=", ""
$body = @{}
if ($ApiRate -ge 0)   { $body.api_rate = $ApiRate }
if ($DeskRate -ge 0)  { $body.desk_rate = $DeskRate }
if ($LatencyMs -ge 0) { $body.latency_ms = $LatencyMs }
$headers = @{ "X-API-Key" = $admin.Trim(); "X-Actor" = "chaos.ps1" }
if ($body.Count -gt 0) {
    $r = Invoke-RestMethod -Method Post -Uri "$BaseUrl/admin/chaos" -Headers $headers -ContentType "application/json" -Body ($body | ConvertTo-Json)
} else {
    $r = Invoke-RestMethod -Uri "$BaseUrl/admin/chaos" -Headers $headers
}
Write-Host ("Chaos now: api_rate={0}  desk_rate={1}  latency_ms={2}" -f $r.api_rate, $r.desk_rate, $r.latency_ms) -ForegroundColor Yellow
Write-Host "Note: chaos settings reset to api\.env values when the API restarts."
