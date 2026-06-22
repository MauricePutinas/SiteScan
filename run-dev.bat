@echo off
REM SiteScan – startet Backend (Port 8077) und Frontend (Port 5247) in zwei Fenstern.
setlocal
set ROOT=%~dp0

echo Starte SiteScan-Backend auf http://localhost:8077 ...
start "SiteScan Backend" cmd /k "cd /d %ROOT%backend && if not exist .venv ( python -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt && .venv\Scripts\python -m playwright install chromium ) && .venv\Scripts\python -m uvicorn app.main:app --port 8077"

echo Starte SiteScan-Frontend auf http://localhost:5247 ...
start "SiteScan Frontend" cmd /k "cd /d %ROOT%frontend && if not exist node_modules ( npm install ) && npm run dev"

echo.
echo SiteScan startet. Browser: http://localhost:5247
endlocal
