# AGENTS.md — AgriMitra AI Development Guidelines

## Non-Negotiable Architecture Rules
- Single-process FastAPI backend bound strictly to `127.0.0.1`.
- SQLite database at `data/agrimitra.db` with WAL, foreign keys, busy timeout, and FTS5.
- React + TypeScript + Vite static PWA served directly by FastAPI in production.
- Never install Docker, WSL, PostgreSQL, Redis, PyTorch, TensorFlow, Transformers, Ollama, local Whisper/OCR/embeddings, ChromaDB, FAISS, or FFmpeg.
- Never hardcode deprecated model IDs (`gemini-2.0-flash`, etc.) — use live model listing APIs with configurable overrides.
- Never expose private API keys to frontend JavaScript or commit `.env` to Git.
- Never invent agricultural diagnoses, numerical confidence scores, weather readings, mandi prices, or chemical dosages.
- Keep deterministic math (financials, unit conversions, FAO-56 irrigation, crop filtering) in pure Python — never delegate arithmetic to an LLM.
- Run Python tests with `.venv\Scripts\python.exe -m pytest backend/tests`.
- Update `docs/PROGRESS.md`, `docs/TEST_RESULTS.md`, and `REQUIREMENTS.md` honestly when changing status.
