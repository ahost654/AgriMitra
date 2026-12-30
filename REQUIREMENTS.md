# AgriMitra AI — Requirements & Status Tracker

Statuses: `NOT_STARTED` | `IN_PROGRESS` | `IMPLEMENTED` | `TESTED` | `BLOCKED`

| # | Requirement | Status | Notes |
|---|---|---|---|
| 1 | No Docker/WSL/GPU/local ML/Postgres/Redis | TESTED | `.venv` total size 65.85 MB; zero prohibited deps |
| 2 | Single FastAPI process on 127.0.0.1:8000 | TESTED | Live Uvicorn benchmarked: 62.29 MB RSS, 68.6 ms `/api/metrics` |
| 3 | SQLite DB with WAL, FK, busy timeout, migrations, FTS5 | TESTED | `data/agrimitra.db` (364 KB), migration `001_initial` applied |
| 4 | Official docs research & `SOURCES.md` | IMPLEMENTED | Verified URLs, deprecated models avoided |
| 5 | AI Provider abstraction (Groq, Gemini, Sarvam AI, fallback, streaming, model discovery) | TESTED | Unit-tested model filtering, mocked 429 fallback, Sarvam mapping/translate; live Groq & Gemini verified |
| 6 | Google Colab notebook (`notebooks/AgriMitra_Colab.ipynb`) Mode B | IMPLEMENTED | 13 cells, valid JSON, 4-bit NF4 + FP16/BF16 auto-detect |
| 7 | AgriChat JSON import into Crop Doctor | TESTED | `test_image_upload_dedup_and_colab_import` passed |
| 8 | Interactive AI Chat + Memory + Token Budget | IMPLEMENTED | Backend + React UI ready; missing-key error tested |
| 9 | Voice Chat (push-to-talk, MediaRecorder, STT, TTS, interrupt) | IMPLEMENTED | Browser native + Groq/Gemini/Sarvam AI backend |
| 10 | Live Camera AI Assistant (frame capture, canvas resize, HTTP stream) | IMPLEMENTED | No continuous video / WebRTC |
| 11 | Crop Doctor (multi-image, IPM, qualitative confidence, history compare) | IMPLEMENTED | Missing Gemini key honest 503 tested |
| 12 | Farm Management (multi-farm/field, Indian units, activity log) | TESTED | CRUD & unit conversion tests passed |
| 13 | Deterministic Crop Recommendation Engine (Kharif/Rabi/Zaid) | TESTED | Hard-constraint rejection verified |
| 14 | Weather Intelligence (Open-Meteo + ET0 + SQLite cache) | IMPLEMENTED | Offline sandbox cannot reach open-meteo.com directly |
| 15 | FAO-56 Irrigation Planner (`ETc = Kc × ET0`) | TESTED | Math & shortage warning verified |
| 16 | Deterministic Financial Planner + Scenarios + Break-even | TESTED | Pure Python arithmetic verified |
| 17 | Market Intelligence (data.gov.in AGMARKNET + CSV import/export/template) | TESTED | CSV import/export/template & missing-key 503 verified |
| 18 | Curated Agricultural Knowledge Base (SQLite FTS5) | TESTED | 7 seeded docs, FTS5 search & stopword sanitization verified |
| 19 | Soil Report Analysis (multimodal extraction + user confirmation + processing overlay) | TESTED | Manual CRUD, numeric coercion, live Gemini extraction & UI overlay implemented |
| 20 | Government Schemes (PM-KISAN, PMFBY, KCC, Soil Health Card, State) | TESTED | Endpoint verified; no Aadhaar/bank data collected |
| 21 | Farm Calendar & Reminders (in-app + browser notifications) | TESTED | Create/toggle verified; closed-browser disclosure included |
| 22 | Multilingual UI (en, te, hi + extensible Indic registry) | IMPLEMENTED | Lightweight i18n dictionary |
| 23 | PWA + Manifest + Service Worker + IndexedDB offline queue | IMPLEMENTED | Built bundle pending Node.js LTS |
| 24 | Settings & Local Profiles (masked keys, diagnostics, backup/restore) | TESTED | Backup validate/restore + secret redaction + PBKDF2 verified |
| 25 | Windows scripts (`install.bat`, `start.bat`, `stop.bat`, `update.bat`, `backup.bat`, `restore.bat`) | IMPLEMENTED | Idempotent, no admin required |
| 26 | Linux scripts (`install.sh`, `start.sh`) | IMPLEMENTED | Native venv + SQLite |
| 27 | Backend automated tests & actual performance measurements | TESTED | 16/16 passing; `docs/TEST_RESULTS.md` & `docs/PERFORMANCE.md` |
| 28 | Frontend build (`npm run build`) & live API tests | IMPLEMENTED | `tsc && vite build` succeeded; Groq & Gemini live-checked; browser UI & Sarvam key pending |
