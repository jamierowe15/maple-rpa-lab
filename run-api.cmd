@echo off
rem Starts Maple Core Banking (API + Loan Desk + dashboard) on http://127.0.0.1:8000
title Maple Core Banking (mock) - close this window to stop
cd /d "%~dp0api"
"%~dp0.venv\Scripts\python.exe" -m uvicorn maple_api.main:app --host 127.0.0.1 --port 8000
