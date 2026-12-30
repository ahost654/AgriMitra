@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Run install.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" scripts\backup.py manual
pause
endlocal
