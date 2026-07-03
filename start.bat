@echo off
chcp 65001 >nul

:: 检查是否有打包好的 EXE
if exist "%~dp0dist\Agent-Forge.exe" (
    echo 🚀 启动 Agent Forge...
    start "" "%~dp0dist\Agent-Forge.exe"
    exit /b 0
)

:: 开发模式启动
echo ⚡ Agent Forge 开发模式
echo.

:: 启动后端
start "Agent Forge - Backend" cmd /c "cd /d %~dp0backend && python main.py"

:: 等后端就绪
timeout /t 2 /nobreak >nul

:: 启动前端
start "Agent Forge - Frontend" cmd /c "cd /d %~dp0frontend && npm run dev"

:: 打开浏览器
timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo 后端: http://localhost:8000
echo 前端: http://localhost:5173
echo.
echo 按任意键关闭所有窗口...
pause >nul
