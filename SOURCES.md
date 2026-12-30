# AgriMitra AI — Verified Sources & References

All external APIs, agricultural datasets, government schemes, and research models referenced by AgriMitra AI are tracked below.

## Research Models & Notebooks

| Name | URL | Purpose | License / Notes |
|---|---|---|---|
| AgriChat Paper | https://arxiv.org/abs/2603.16934 | "AgriChat: A Multimodal Large Language Model for Agriculture Image Understanding" (Boudiaf, Hussain, Javed) | Academic paper |
| AgriChat GitHub | https://github.com/boudiafA/AgriChat | Official repository, inference notes, AgriMM benchmark overview | Apache 2.0 (code); AgriMM dataset research-only |
| AgriChat Hugging Face | https://huggingface.co/boudiafA/AgriChat | Official LoRA adapter weights | Loaded only inside Google Colab GPU runtime |
| Base Model | https://huggingface.co/llava-hf/llava-onevision-qwen2-7b-ov-hf | LLaVA-OneVision Qwen2-7B multimodal backbone (SigLIP-SO400M + Qwen2-7B) | Used in Colab with 4-bit quantization where supported |
| Google Colab | https://colab.research.google.com/ | Free-tier experimental GPU runtime for Mode B AgriChat evaluation | Interactive compute only |
| Google Colab FAQ | https://research.google.com/colaboratory/faq.html | Usage limits, idle timeout, and prohibitions on persistent hosting/tunnels/proxies | Reviewed before integration design |

## External AI & Data APIs

| Provider | Documentation / Portal | Usage in AgriMitra AI | Free Tier / Auth |
|---|---|---|---|
| Gemini API | https://ai.google.dev/ | Multimodal vision (Crop Doctor, Live Camera, Soil Reports), fallback chat, audio understanding | API key from https://aistudio.google.com/apikey; free tier subject to RPM/RPD limits. Deprecated 2.0-flash shut down; use auto-discovery via `GET /v1beta/models`. |
| Groq API | https://console.groq.com/docs | Primary fast text chat & Whisper speech-to-text (`whisper-large-v3-turbo`) | API key from https://console.groq.com/keys; free tier subject to rate limits. Model IDs auto-discovered via `GET /openai/v1/models`. |
| Open-Meteo | https://open-meteo.com/ | Current weather, hourly/7-day forecasts, `et0_fao_evapotranspiration` (FAO-56 Penman-Monteith) | No API key required for non-commercial use (`https://api.open-meteo.com/v1/forecast`); ~10,000 calls/day free limit. |
| data.gov.in / AGMARKNET | https://www.data.gov.in/ / https://agmarknet.gov.in/ | Current daily mandi prices resource `9ef84268-d588-465a-a308-a864a43d0070` | Free API key required from data.gov.in; CSV import fallback works without key. |
| Bhashini (ULCA / Dhruva) | https://dhruva-api.bhashini.gov.in/services/inference/pipeline | Optional Indian-language ASR / NMT / TTS pipeline | Optional credentials via Bhashini developer portal; `getModelsPipeline` for service discovery. |
| AI4Bharat | https://github.com/AI4Bharat | Reference for Indian language models (IndicTrans2, Vistaar/IndicWhisper) | Referenced only — NO local models downloaded onto user laptop. |

## Agricultural Knowledge & Crop Parameters

| Source | URL | What is Used |
|---|---|---|
| FAO-56 Irrigation & Drainage Paper 56 | https://www.fao.org/ | Table 12 single crop coefficients (`Kc_ini`, `Kc_mid`, `Kc_end`) and `ETc = Kc × ET0` methodology |
| ICAR | https://icar.gov.in/ | Integrated Pest Management (IPM) principles, soil health & seasonal cropping guidance |
| PJTAU | https://www.pjtau.edu.in/ | Regional Kharif/Rabi/Zaid guidance for Telangana & South/Central Indian crops |

## Official Government Schemes (India)

| Scheme | Official Portal | Verification Date |
|---|---|---|
| PM-KISAN | https://pmkisan.gov.in | 2026-12-29 |
| PMFBY (Crop Insurance) | https://pmfby.gov.in | 2026-12-29 |
| Kisan Credit Card / Kisan Rin Portal | https://fasalrin.gov.in / https://www.jansamarth.in | 2026-12-29 |
| Soil Health Card | https://soilhealth.dac.gov.in | 2026-12-29 |
| Telangana Rythu Bharosa / State portals | https://www.agri.telangana.gov.in | Verify directly on state portal for current cycle |

## Notes on Deprecated / Avoided Identifiers

- `gemini-2.0-flash` and `gemini-2.0-flash-lite` are shut down per official Gemini docs. Do NOT hardcode them.
- `llama-3.3-70b-versatile` and `llama-3.1-8b-instant` had deprecation cycles on Groq free/developer tier. Always prefer live `/models` discovery with graceful fallback ordering.
- Model discovery runs only when configured and caches results in memory/SQLite without silently switching to paid tiers.
