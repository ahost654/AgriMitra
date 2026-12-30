@echo off
setlocal EnableExtensions
title AgriMitra AI Server (127.0.0.1:8000)

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Please double-click install.bat first.
    pause
    exit /b 1
)

if not exist "frontend\dist\index.html" (
    echo [NOTICE] Built frontend not found at frontend\dist\index.html.
    echo The API backend will start at http://localhost:8000/api/docs
    echo To enable the full PWA UI, install Node.js LTS and re-run install.bat.
    echo.
)

REM Check if port 8000 is already occupied
netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo [INFO] Port 8000 is already listening. Opening http://localhost:8000 ...
    start "" "http://localhost:8000"
    exit /b 0
)

REM Record current launcher PID marker cleanly via PowerShell helper and start Uvicorn (1 worker)
echo Starting AgriMitra AI on http://127.0.0.1:8000 ...
echo Press Ctrl+C in this window (or run stop.bat) to shut down safely.
echo.

start "" /b powershell -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { Start-Sleep -Milliseconds 500; try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process 'http://localhost:8000'; break } } catch {} }"

powershell -NoProfile -Command "$p = Start-Process -FilePath '.venv\Scripts\python.exe' -ArgumentList '-m','uvicorn','backend.app.main:app','--host','127.0.0.1','--port','8000','--workers','1' -PassThru -NoNewWindow; Set-Content -Path 'data\agrimitra.pid' -Value $p.Id; $p.WaitForExit(); Remove-Item -Path 'data\agrimitra.pid' -ErrorAction SilentlyContinue"

endlocal
