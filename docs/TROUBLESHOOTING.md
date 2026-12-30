# Troubleshooting

1. **Node.js / npm missing during `install.bat`**:
   Install **Node.js LTS** from https://nodejs.org/, reopen a terminal or double-click `install.bat` again to build `frontend/dist`.
2. **Backend starts with `"backend_running_frontend_not_built"`**:
   The FastAPI backend is working (`http://127.0.0.1:8000/api/docs`), but `frontend/dist/index.html` has not been built yet. Run `npm install && npm run build` inside `frontend/` (or re-run `install.bat` after installing Node.js).
3. **AI chat or Crop Doctor says "No AI provider configured"**:
   Open **Settings**, add your free Groq and/or Gemini API key, click **Save Configuration**, then click **Test Providers & Discover Models**.
4. **429 / Quota error**:
   Free-tier rate limits were temporarily reached. Wait a moment; if both Groq and Gemini are configured, text chat falls back automatically.
5. **Camera or microphone blocked**:
   Always open AgriMitra AI via **`http://localhost:8000`** (or `http://127.0.0.1:8000`), which browsers treat as a secure context for camera/mic/PWA permissions.
6. **Port 8000 already in use**:
   Run `stop.bat` to stop an existing AgriMitra AI instance. If another app uses port 8000, change `APP_PORT` in `.env`.
7. **Indian-language voice not reading aloud**:
   Browser `speechSynthesis` depends on OS-installed voices (Windows Telugu/Hindi voice packs). If missing, configure optional Bhashini TTS or install the language voice in Windows Settings.
