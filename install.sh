#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=== AgriMitra AI Lightweight Linux Installer ==="
command -v python3 >/dev/null || { echo "Install python3 and python3-venv first."; exit 1; }

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

if command -v npm >/dev/null; then
  (cd frontend && npm install && npm run build)
else
  echo "NOTICE: Node.js/npm not found; install Node.js LTS to build frontend/dist."
fi

.venv/bin/python scripts/setup.py
echo "Done. Run ./start.sh to start AgriMitra AI on http://127.0.0.1:8000"
