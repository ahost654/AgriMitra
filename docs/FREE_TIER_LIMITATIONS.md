# Free-Tier Limitations

- **Gemini API Free Tier**: Enforces strict RPM/RPD/TPM limits that change periodically. Prompts/responses on the free tier may be used by Google to improve products per official terms. Deprecated `gemini-2.0-flash` models are retired; AgriMitra AI auto-discovers active models via `/v1beta/models`.
- **Groq API Free Tier**: Subject to per-minute token/request caps. Legacy models like `llama-3.3-70b-versatile` had deprecation cycles; AgriMitra AI auto-discovers active models via `/openai/v1/models`.
- **Open-Meteo**: Free for non-commercial use (~10,000 calls/day). Cached in SQLite for 60 minutes by default.
- **data.gov.in AGMARKNET**: Requires free API key; daily updates may lag depending on mandi reporting. CSV import fallback is always available.
- **Google Colab Free Tier**: No guaranteed GPU type or uptime, idle timeouts apply, ephemeral disk. Not usable as a 24/7 inference backend.
- **Paid Fallback Safety**: `ALLOW_PAID_PROVIDER_FALLBACK=false` by default — AgriMitra AI never silently activates paid services.
