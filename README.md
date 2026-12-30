# AgriMitra AI

Ultra-lightweight, local-first agricultural assistant PWA designed for Windows 8GB RAM laptops with **no Docker, no WSL, no GPU, and no dedicated server**.

## Key Features
- **Single-process FastAPI + SQLite** backend (`http://127.0.0.1:8000`) serving a built **React + TypeScript + Vite PWA**.
- **Voice-first AI Assistant** with streaming chat, persistent farm memory, token budgeting, Groq primary + Gemini fallback, and browser-native speech synthesis.
- **Crop Doctor & Live Camera AI** with compressed still-frame capture, qualitative IPM-focused diagnostics, multi-image support, and **Google Colab AgriChat JSON import (Mode B)**.
- **Deterministic Farm Engines**: Kharif/Rabi/Zaid crop recommendations, FAO-56 irrigation planner (`ETc = Kc × ET0`), financial planner with conservative/moderate/optimistic scenarios, and Indian unit conversions (acre, hectare, gunta, kg, quintal, tonne, litre, INR).
- **Live Data & Knowledge**: Open-Meteo weather + ET₀ (cached in SQLite), data.gov.in AGMARKNET mandi prices (with CSV import fallback), SQLite FTS5 curated agricultural knowledge base, soil report extraction, government schemes, and farm calendar.
- **Offline PWA**: Service Worker shell + IndexedDB cache for farm records, diagnoses, chats, calculators, and offline question drafts.

## Prerequisites
- **Python 3.11+** (verified with Python 3.14.6)
- **Node.js 20 LTS+** (required to build the frontend once; install from https://nodejs.org/)
- Optional free API keys: Gemini (https://aistudio.google.com/apikey), Groq (https://console.groq.com/keys), data.gov.in (https://www.data.gov.in/)

## Quick Start (Windows)
1. Double-click `install.bat` (creates `.venv`, installs lightweight packages, builds frontend, initializes SQLite, runs credential wizard & smoke tests).
2. Double-click `start.bat` (starts backend on `http://localhost:8000` and opens your browser).
3. Double-click `stop.bat` to safely stop only AgriMitra AI's backend process.

## Other Scripts
- `backup.bat` / `restore.bat` — Consistent SQLite + uploads backup/restore in `data/backups/` (excludes unencrypted `.env` secrets).
- `update.bat` — Refresh dependencies, rebuild frontend, apply new migrations.
- `install.sh` / `start.sh` — Lightweight native Linux compatibility scripts.

## Documentation
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [REQUIREMENTS.md](REQUIREMENTS.md)
- [SOURCES.md](SOURCES.md)
- [docs/API_KEYS.md](docs/API_KEYS.md)
- [docs/COLAB_SETUP.md](docs/COLAB_SETUP.md)
- [docs/FREE_TIER_LIMITATIONS.md](docs/FREE_TIER_LIMITATIONS.md)
- [docs/PERFORMANCE.md](docs/PERFORMANCE.md)
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
