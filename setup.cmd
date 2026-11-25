@echo off
rem Double-click me. Runs setup.ps1 without changing your PowerShell execution policy.
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
echo.
pause
