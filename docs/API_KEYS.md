# API Keys & Credentials Guide

AgriMitra AI runs completely locally with **zero mandatory paid subscriptions**. Enter credentials directly into the local `.env` file, the `install.bat` wizard, or **Settings** inside the app — **never paste secret keys into chat or commit `.env` to Git**.

| Credential | Purpose | Mandatory? | Free Tier? | Official Link |
|---|---|---|---|---|
| `GEMINI_API_KEY` | Crop Doctor vision, Live AI Camera, soil report extraction, fallback chat & audio | Optional (required for image diagnosis) | Yes (rate-limited via AI Studio) | https://aistudio.google.com/apikey |
| `GROQ_API_KEY` | Primary fast AI chat & Whisper speech-to-text | Optional (recommended for fast chat/STT) | Yes (rate-limited via GroqCloud) | https://console.groq.com/keys |
| `DATA_GOV_IN_API_KEY` | Live AGMARKNET daily mandi prices | Optional (CSV import works without it) | Yes (free OGD account) | https://www.data.gov.in/ |
| `HF_TOKEN` | Only if gated weights are needed in Google Colab | Optional | Yes | https://huggingface.co/settings/tokens |
| `SARVAM_API_KEY` | Optional Indian-language STT / Translation / TTS (`saaras:v4`, `sarvam-translate:v1`, `bulbul:v3`) | Optional | Yes (free signup credits) | https://dashboard.sarvam.ai/ |
| **Open-Meteo** | Weather forecasts & FAO-56 ET₀ | **No key needed** | Yes (non-commercial) | https://open-meteo.com/ |

## What Works Without Any API Keys?
- Farm management, fields, crop cycles, expenses, and Indian unit conversions.
- Deterministic crop recommendation engine (Kharif/Rabi/Zaid).
- FAO-56 irrigation planner (`ETc = Kc × ET₀`).
- Deterministic farm financial planner (break-even + 3 scenarios).
- Live weather & ET₀ forecasts (Open-Meteo).
- Market price CSV import.
- Curated ICAR/FAO/PJTAU agricultural knowledge base (SQLite FTS5).
- Government schemes reference.
- Farm calendar & local reminders.
- Manual Soil Health Card entry & recommendations.
- Google Colab AgriChat JSON import (Mode B).
- Backup & restore.
