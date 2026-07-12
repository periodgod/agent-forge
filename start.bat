@echo off
chcp 65001 >nul 2>&1

REM Check for built EXE first
if exist "%~dp0dist\Agent-Forge.exe" (
    echo Starting Agent Forge...
    start "" "%~dp0dist\Agent-Forge.exe"
    exit /b 0
)

REM Dev mode
echo ================================================
echo   Agent Forge - Dev Mode Launcher
echo ================================================
echo.
echo Starting backend...
start "Agent-Forge-Backend" cmd /c "cd /d %~dp0backend && python main.py"

timeout /t 2 /nobreak >nul

echo Starting frontend...
start "Agent-Forge-Frontend" cmd /c "cd /d %~dp0frontend && npm run dev"

timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo Backend : http://localhost:8000
echo Frontend: http://localhost:5173
echo.
echo Close this window when done.
pause >nul
