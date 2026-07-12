@echo off
chcp 65001 >nul 2>&1
cls
echo ================================================
echo         Agent Forge - One-Click Builder
echo ================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+
    echo          Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/4] Installing backend dependencies...
cd /d "%~dp0backend"
python -m pip install -r requirements.txt -q 2>&1
if errorlevel 1 (
    echo [WARN] Some packages may have failed, continuing...
)

echo [2/4] Building frontend...
cd /d "%~dp0frontend"
call npm install -q 2>&1
call npx vite build --outDir ../backend/static --emptyOutDir 2>&1
if errorlevel 1 (
    echo [ERROR] Frontend build failed!
    pause
    exit /b 1
)

echo [3/4] Installing PyInstaller...
cd /d "%~dp0backend"
python -m pip install pyinstaller -q 2>&1

echo [4/4] Building EXE (this may take 3-5 minutes)...
echo.
python build_exe.py

if exist "%~dp0dist\Agent-Forge.exe" (
    echo.
    echo ================================================
    echo   SUCCESS! EXE created at:
    echo   %~dp0dist\Agent-Forge.exe
    echo ================================================
) else (
    echo.
    echo [FAILED] EXE was not created. Check errors above.
)

pause
