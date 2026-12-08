@echo off
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PYTHONUNBUFFERED=1"
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] .venv not found. Please run install.bat first.
    pause
    exit /b 1
)

echo Starting Gesture Mouse without camera preview...
echo The camera is still working. Press Ctrl+Alt+Q to quit.
echo Keep this console visible for the first test and watch [STATUS].
echo You can minimize it after everything works.
echo.

".venv\Scripts\python.exe" main.py --no-window

echo.
echo Gesture Mouse stopped.
pause
