@echo off
cd /d "%~dp0"

echo ============================================================
echo  Gesture Mouse - Dependency Installer
echo  Requires Python 3.11 (MediaPipe does not support Python 3.14)
echo ============================================================
echo.

py -3.11 -c "import sys" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.11 was not found.
    echo Install Python 3.11 and enable "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment .venv ...
    py -3.11 -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Existing .venv found, skipping creation.
)

rem Some Windows profiles have an unwritable TEMP directory, which makes pip hang.
set "TEMP=%~dp0.piptemp"
set "TMP=%~dp0.piptemp"
if not exist "%TEMP%" mkdir "%TEMP%"

set "PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple"
echo [2/3] Installing wheel ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --no-input wheel
if errorlevel 1 (
    echo [ERROR] Failed to install wheel. Check your network.
    pause
    exit /b 1
)

echo [3/3] Installing project dependencies from the lock file ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --no-input ^
    --no-deps --no-build-isolation -r requirements-lock.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Install complete. Double-click run.bat to start.
pause
