# Test Results

Date: 2026-12-30
Environment: Windows 11 (Python 3.14.5, Node.js v24.14.1, single-process `.venv`, no GPU, no Docker, no WSL).
Command: `.venv\Scripts\python.exe -m pytest backend\tests -v`

## Automated Backend Results
- **Total**: 16 passed, 0 failed (1 deprecation warning from Starlette's `TestClient` regarding `httpx2`).
- **Fixed during verification**:
  1. `backend/app/api/health.py` — added 64-bit `ctypes` `restype`/`argtypes` for `GetCurrentProcess` & `GetProcessMemoryInfo` (fixed Windows fatal exception `0xc0000008`).
  2. `backend/app/database.py` & `backend/app/services/backup_service.py` — tracked all open SQLite connections across threads (`close_all_connections()`) and used SQLite `backup()` API during restore (fixed Windows `PermissionError [WinError 32]` on `-wal`).
  3. `backend/app/security.py` — filtered FTS5 boolean stopwords (`and`, `or`, `not`, `near`) in `sanitize_fts_query`.
  4. `backend/app/config.py` — changed `load_dotenv(..., override=False)` so explicit env vars / pytest `monkeypatch` are never overwritten by `.env`.

## Passed Test Suites
| Suite | Tests | Verified Behavior |
|---|---|---|
| `test_agriculture.py` | 4 | Indian unit conversions (acre/gunta/hectare/quintal/tonne/INR), hard-constraint crop filtering (rejects rice on low water, wheat in Kharif), FAO-56 `ETc = Kc × ET0` irrigation math & shortage warning, deterministic financial planner (ROI, break-even, 3 scenarios). |
| `test_api.py` | 8 | Health/metrics endpoints, farms/calendar/FTS5 knowledge/schemes CRUD, image upload SHA-256 deduplication & Colab AgriChat JSON import, AGMARKNET CSV import/export/template, Soil Report CRUD & numeric coercion, backup create/validate/restore confirmation guard, honest missing-key error responses (no fabricated AI answers), notebook download & path-traversal blocking. |
| `test_providers_security.py` | 4 | Auto-discovery filtering excludes deprecated `gemini-2.0-flash` & non-text models, secret masking/redaction/PBKDF2 hashing/FTS5 sanitization/SSRF guard, mocked Groq→Gemini fallback on 429 quota error, Sarvam AI language code mapping & mocked translation. |

## Verified Builds & Live Checks
- **Frontend build (`cd frontend && npm run build`)**: Passed (`tsc && vite build`, 0 errors).
- **Live provider discovery (`scripts/check_providers.py`)**: Groq (`openai/gpt-oss-20b`, 11 models) and Gemini (`gemini-4-hydrogen`, 50 models) verified ready; `data.gov.in` key configured (`api.data.gov.in` timed out from this network).
- **Live Soil Report extraction**: Verified `AIOrchestrator.extract_soil_report` with Gemini (`gemini-4-hydrogen`) on a synthetic Soil Health Card JPEG.

## Not Yet End-to-End Tested (Explicitly Disclosed)
- **Live Sarvam AI calls**: Pending user `SARVAM_API_KEY` in `.env` / Settings (Groq/Gemini translation & STT + browser speech work without it).
- **Live `data.gov.in` AGMARKNET sync**: Timed out (`httpx.ReadTimeout`) from this network; local CSV import/export/template endpoints pass.
- **AgriChat 7B GPU inference**: Designed for Google Colab Free Tier (`notebooks/AgriMitra_Colab.ipynb`, Mode B). Not run locally on CPU-only laptop.
- **PWA offline / Camera / Microphone browser UI**: Requires opening `http://localhost:8000` in a real browser.
