@echo off
setlocal EnableExtensions
title AgriMitra AI — Windows Installer

echo ==============================================================
echo   AgriMitra AI — Ultra-Lightweight Local Installer (Windows)
echo   NO Docker | NO WSL | NO GPU | NO Admin Required
echo ==============================================================
echo.

cd /d "%~dp0"

REM 1. Detect Python
where python >nul 2>&1
if errorlevel 1 (
    echo [MISSING] Python 3.11+ was not found in PATH.
    echo Install from: https://www.python.org/downloads/windows/
    echo Be sure to check "Add Python to PATH".
    pause
    exit /b 1
)
python --version

REM 2. Detect Node.js & npm
set "HAS_NODE=1"
where node >nul 2>&1
if errorlevel 1 set "HAS_NODE=0"
where npm >nul 2>&1
if errorlevel 1 set "HAS_NODE=0"

if "%HAS_NODE%"=="0" (
    echo.
    echo [NOTICE] Node.js / npm not found in PATH.
    echo The Python backend will still install cleanly, but building frontend/dist requires Node.js LTS.
    echo Official download: https://nodejs.org/
    echo.
) else (
    node --version
    npm --version
)

REM 3. Detect Git (optional)
where git >nul 2>&1
if errorlevel 1 (
    echo [INFO] Git not found (optional).
) else (
    git --version
)

REM 4. Create project virtual environment (idempotent)
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Creating local virtual environment in .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

REM 5. Install lightweight Python dependencies inside .venv only
echo.
echo Installing lightweight Python dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Python package installation failed.
    pause
    exit /b 1
)

REM 6. Build frontend PWA if Node.js is available
if "%HAS_NODE%"=="1" (
    echo.
    echo Installing frontend dependencies and building static PWA...
    pushd frontend
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
    call npm run build
    if errorlevel 1 (
        popd
        echo [ERROR] Frontend build failed.
        pause
        exit /b 1
    )
    popd
) else (
    echo.
    echo [SKIPPED] Frontend build skipped because Node.js is missing.
    echo Install Node.js LTS from https://nodejs.org/ and re-run install.bat.
)

REM 7. Initialize directories, SQLite DB, .env, and credential wizard
echo.
".venv\Scripts\python.exe" scripts\check_environment.py
".venv\Scripts\python.exe" scripts\setup.py

REM 8. Smoke tests
echo.
echo Running smoke tests...
".venv\Scripts\python.exe" -m pytest backend\tests -q
if errorlevel 1 (
    echo [WARNING] Some tests reported issues. Check output above.
)

echo.
echo ==============================================================
echo   Installation complete! Double-click start.bat to launch.
echo   URL: http://localhost:8000
echo ==============================================================
pause
endlocal
