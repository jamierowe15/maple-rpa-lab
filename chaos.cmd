@echo off
rem Examples:  chaos.cmd -ApiRate 1        (core banking down)
rem            chaos.cmd -DeskRate 0.3     (Loan Desk flaky)
rem            chaos.cmd -ApiRate 0 -DeskRate 0 -LatencyMs 0   (back to normal)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\chaos.ps1" %*
