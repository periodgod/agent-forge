@echo off
chcp 65001 >nul
echo ╔══════════════════════════════════════════╗
echo ║        Agent Forge 一键构建脚本          ║
echo ╚══════════════════════════════════════════╝
echo.

:: 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 未找到 Python，请先安装 Python 3.10+
    echo    下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/4] 安装后端依赖...
cd /d "%~dp0backend"
python -m pip install -r requirements.txt -q

echo [2/4] 构建前端...
cd /d "%~dp0frontend"
call npm install -q
call npx vite build --outDir ../backend/static --emptyOutDir

echo [3/4] 安装打包工具...
cd /d "%~dp0backend"
python -m pip install pyinstaller -q

echo [4/4] 打包 EXE...
python build_exe.py

echo.
echo 完成后在 agent-forge\dist\Agent-Forge.exe 找到你的程序！
pause
