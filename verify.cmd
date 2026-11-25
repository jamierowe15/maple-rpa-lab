@echo off
rem Compares the robots' results with input\expected_outcomes.csv
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" "%~dp0tools\verify_run.py" %*
echo.
pause
