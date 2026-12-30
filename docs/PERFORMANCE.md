# Actual Performance & Memory Measurements

Measured on: **2026-12-29** (Windows 11, Python 3.14.6, 12 logical CPUs, single-process Uvicorn `--workers 1` bound to `127.0.0.1:8000`).

| Metric | Measured Value | Target / Note |
|---|---|---|
| Backend RSS Memory (idle, serving API) | **62.29 MB** | Leaves **~638 MB** headroom under the 700 MB total runtime target for one browser tab PWA |
| `.venv` Disk Footprint | **65.85 MB** | Ultra-lightweight (no PyTorch/Transformers/CUDA/Docker) |
| SQLite DB Size (with schema + 7 FTS5 docs) | **364 KB** (372,736 bytes) | Scales slowly with local chats/reports; images stored as compressed JPEGs on disk |
| Cold Startup Time (process spawn → `/api/health` 200) | **9.72 s** | One-time Python/FastAPI import inside OneDrive-synced folder |
| `/api/metrics` Response Latency | **68.6 ms** | Localhost loopback |
| Browser Tab Memory & Bundle Size | **Not yet measured** | Pending Node.js LTS installation to build `frontend/dist` |

## Optimization Notes
- SQLite page cache capped via `PRAGMA cache_size = -8000` (~8 MB).
- Uploaded images resized to `MAX_IMAGE_DIMENSION=1280` (640 px in camera low-bandwidth mode), JPEG compressed, EXIF stripped, and SHA-256 deduplicated.
- Weather cache pruned to `MAX_CACHE_ENTRIES=100`.
- Frontend pages lazy-loaded via `React.lazy()` so secondary views never bloat initial load.
- AI concurrency bounded by `asyncio.Semaphore(MAX_CONCURRENT_AI_REQUESTS=2)`.
- Audio clips processed strictly in memory and never saved permanently.
