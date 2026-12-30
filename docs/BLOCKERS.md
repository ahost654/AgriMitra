# Blockers & External Dependencies

| Blocker | Impact | Status / Workaround |
|---|---|---|
| Node.js & npm not installed in current Windows environment | Cannot run `npm install` / `npm run build` for `frontend/dist` yet | Install Node.js LTS from https://nodejs.org/ and re-run `install.bat`. Complete frontend source code is ready. |
| Git not installed in current Windows environment | Optional for local execution | Not required to run the app. |
| Missing live API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, `DATA_GOV_IN_API_KEY`) | Live cloud AI chat/vision/STT and live AGMARKNET sync cannot be end-to-end verified against live endpoints | Automated tests verify fallback, error handling, and mocked provider flows. Enter keys locally via Settings or `.env`. |
| No local GPU / Colab session connected | AgriChat 7B inference cannot be executed locally | Use Mode B (`notebooks/AgriMitra_Colab.ipynb`) on Google Colab Free Tier and import JSON into Crop Doctor. |
| Sandboxed environment has no outbound network | Cannot live-probe `open-meteo.com` inside automated sandbox command | Open-Meteo client, caching, and stale fallback implemented and unit-tested. Verify live on user network. |
