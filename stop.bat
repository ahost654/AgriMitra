@echo off
setlocal
cd /d "%~dp0"

if not exist "data\agrimitra.pid" (
    echo No running AgriMitra AI PID file found at data\agrimitra.pid.
    exit /b 0
)

set /p APP_PID=<data\agrimitra.pid
echo Stopping AgriMitra AI process PID %APP_PID% ...
taskkill /PID %APP_PID% /T /F >nul 2>&1
if errorlevel 1 (
    echo Process %APP_PID% was already stopped.
) else (
    echo Stopped AgriMitra AI cleanly.
)
del /q "data\agrimitra.pid" >nul 2>&1
endlocal
