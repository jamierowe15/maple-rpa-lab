<#
.SYNOPSIS
    Analyzes and packs every UiPath project under uipath\ with the UiPath CLI.
    Libraries are packed first and exposed through a local NuGet feed, so
    processes that depend on MapleLoan.Common can be packed without Orchestrator.
    Used by .github/workflows/ci.yml (windows-latest) and runnable locally.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools\ci\uipath-build.ps1
#>
param([string]$Out = "out\packages", [string]$CliVersion = "25.10.21")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root

$projects = @(Get-ChildItem -Path (Join-Path $root "uipath") -Recurse -Filter "project.json" |
    Where-Object { $_.FullName -notmatch "\\\.local\\" })
if ($projects.Count -eq 0) {
    Write-Host "No UiPath projects committed yet (uipath\*\project.json) - nothing to pack. This is expected before Day 1."
    exit 0
}

$toolDir = Join-Path $root ".uipcli"
$cli = Join-Path $toolDir "uipcli.exe"
if (-not (Test-Path $cli)) {
    dotnet tool install UiPath.CLI.Windows --tool-path $toolDir --version $CliVersion
    if ($LASTEXITCODE -ne 0) { throw "Could not install UiPath.CLI.Windows $CliVersion" }
}

$outDir = Join-Path $root $Out
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$reports = Join-Path $root "out\analyzer"
New-Item -ItemType Directory -Force -Path $reports | Out-Null

$nugetConfig = Join-Path $root "out\nuget.config"
@"
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <add key="maple-local" value="$outDir" />
    <add key="UiPath-Official" value="https://uipath.pkgs.visualstudio.com/Public.Feeds/_packaging/UiPath-Official/nuget/v3/index.json" />
    <add key="nuget.org" value="https://api.nuget.org/v3/index.json" />
  </packageSources>
</configuration>
"@ | Set-Content -Path $nugetConfig -Encoding UTF8

# Libraries first
$libraryFirst = @{ Expression = { $j = Get-Content $_.FullName -Raw | ConvertFrom-Json; if ($j.designOptions.outputType -eq "Library") { 0 } else { 1 } } }
$ordered = $projects | Sort-Object -Property $libraryFirst, @{ Expression = { $_.FullName } }

$failed = @()
foreach ($p in $ordered) {
    $name = (Get-Content $p.FullName -Raw | ConvertFrom-Json).name
    Write-Host ""
    Write-Host "=== $name ($($p.Directory.Name))" -ForegroundColor Cyan

    & $cli package analyze $p.FullName --resultPath (Join-Path $reports "$name.json") --traceLevel Information
    if ($LASTEXITCODE -ne 0) { Write-Host "Workflow Analyzer reported problems for $name" -ForegroundColor Yellow; $failed += "$name (analyze)" }

    & $cli package pack $p.FullName -o $outDir --nugetConfigFilePath $nugetConfig --traceLevel Information
    if ($LASTEXITCODE -ne 0) { $failed += "$name (pack)" }
}

Write-Host ""
Get-ChildItem $outDir -Filter *.nupkg | ForEach-Object { Write-Host "  package: $($_.Name)" -ForegroundColor Green }
if ($failed.Count -gt 0) { throw "Failed: $($failed -join ', ')" }
