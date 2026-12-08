@echo off
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] .venv not found. Please run install.bat first.
    pause
    exit /b 1
)

echo Starting Gesture Mouse...
".venv\Scripts\python.exe" main.py %*

if errorlevel 1 (
    echo.
    echo Program exited with an error. See messages above.
    pause
)
