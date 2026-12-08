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

echo Starting Gesture Mouse with a click-through preview...
echo The camera preview stays visible, but clicks pass through it.
echo Minimize this console, then operate any window behind the preview.
echo Press Ctrl+Alt+M to minimize/restore the preview.
echo Press Ctrl+Alt+Q to quit.
echo.

".venv\Scripts\python.exe" main.py --click-through

echo.
echo Gesture Mouse stopped.
pause
