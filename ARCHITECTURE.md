# AgriMitra AI — Lightweight Local Architecture

## Design Constraints

Target hardware: Windows laptop, 13th-gen Intel U-series CPU, 8GB RAM, no dedicated GPU, no VPS/server.
Memory target: <700MB total application runtime RAM (single backend process + single browser tab PWA).

Strictly excluded: Docker, WSL, Kubernetes, PostgreSQL, pgvector, Redis, Celery, RabbitMQ, Nginx, Apache, CUDA, local PyTorch/TensorFlow/Transformers/Ollama/Whisper/OCR/embeddings/ChromaDB/FAISS, FFmpeg (unless essential).

## System Topology

```text
Browser PWA (React + TypeScript + Vite + Tailwind CSS + IndexedDB + Service Worker)
        |  (http://127.0.0.1:8000 — localhost secure context for mic/camera/PWA)
        v
Single Local FastAPI Process (Uvicorn, 1 worker, bound strictly to 127.0.0.1)
        |
        |-- SQLite DB (data/agrimitra.db, WAL mode, FK ON, FTS5 knowledge search)
        |-- Local File Storage (data/uploads/, data/backups/, data/knowledge/)
        |-- Deterministic Engines (crop recommender, FAO-56 irrigation, finances, units)
        |-- AI Provider Layer (async httpx, timeouts, bounded retries, streaming, fallback)
        |       |-- Groq API (primary chat + Whisper STT)
        |       |-- Gemini API (multimodal vision, fallback chat, audio, soil OCR)
        |       |-- Bhashini API (optional regional ASR/NMT/TTS)
        |-- Open Data Integrations
        |       |-- Open-Meteo (weather + ET0, SQLite cached)
        |       |-- data.gov.in AGMARKNET (mandi prices, SQLite cached + CSV import)
        |-- Google Colab Experimental Workflow (Mode B: JSON export/import; optional Mode C interface)
```

## Security Boundaries

- Backend binds to `127.0.0.1` only.
- Frontend never holds or receives raw private API keys (only masked previews).
- Path traversal protection for uploads, knowledge files, and backups.
- Upload size limit (`MAX_UPLOAD_MB`), Pillow decompression bomb cap, dimension resizing, EXIF stripping.
- SQL queries strictly parameterized; FTS5 queries sanitized against syntax injection.
- CORS restricted to configured localhost origins.
- Local auth optional (PBKDF2-HMAC-SHA256 salted password hash if enabled).
- Secrets redacted in logs, diagnostics, and backup archives.
- No Aadhaar or banking credentials collected.

## Colab Modes

- **Mode A (Default)**: 100% API mode via Groq + Gemini. Works without Colab.
- **Mode B (Supported)**: Interactive AgriChat evaluation in `notebooks/AgriMitra_Colab.ipynb` exporting structured JSON that Crop Doctor imports locally.
- **Mode C (Interface Only)**: Extensible remote endpoint hook in `AgriChatColabProvider` — disabled by default because Colab Free Tier prohibits persistent web hosting, unauthorized tunnels, and idle bypasses.

## Offline Strategy

- Production static build served directly by FastAPI from `frontend/dist`.
- Service Worker caches app shell and static assets.
- IndexedDB caches farm profiles, conversations, diagnosis reports, reminders, and queues offline question/image drafts for sync when online.
- Deterministic calculators (Financial Planner, Unit Converter, Irrigation baseline, Crop Recommender using local rules, Calendar, Knowledge FTS5) remain functional offline.
- Cloud AI inference explicitly requires internet connectivity and shows honest offline errors.
