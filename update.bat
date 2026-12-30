@echo off
setlocal
cd /d "%~dp0"
echo Updating AgriMitra AI (preserving .env, data\agrimitra.db, and uploads)...

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    ".venv\Scripts\python.exe" scripts\setup.py --non-interactive
)

where npm >nul 2>&1
if not errorlevel 1 (
    pushd frontend
    call npm install
    call npm run build
    popd
)

echo Update complete!
pause
endlocal
