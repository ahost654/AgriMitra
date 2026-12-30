"""Configuration management for AgriMitra AI.

Reads environment variables from a local gitignored `.env` file without ever
exposing raw secrets to frontend clients.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from dotenv import dotenv_values, load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"
ENV_EXAMPLE_PATH = BASE_DIR / ".env.example"
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
MIGRATIONS_DIR = BASE_DIR / "backend" / "migrations"
NOTEBOOK_PATH = BASE_DIR / "notebooks" / "AgriMitra_Colab.ipynb"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH, override=False)


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return max(minimum, int(raw.strip()))
    except ValueError:
        return default


def _get_path(name: str, default_rel: str) -> Path:
    raw = os.getenv(name, "").strip()
    path = Path(raw) if raw else (BASE_DIR / default_rel)
    if not path.is_absolute():
        path = (BASE_DIR / path).resolve()
    return path


@dataclass
class Settings:
    app_name: str = "AgriMitra AI"
    app_env: str = "local"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_secret: str = ""
    database_path: Path = field(default_factory=lambda: BASE_DIR / "data" / "agrimitra.db")
    upload_directory: Path = field(default_factory=lambda: BASE_DIR / "data" / "uploads")
    backup_directory: Path = field(default_factory=lambda: BASE_DIR / "data" / "backups")
    knowledge_directory: Path = field(default_factory=lambda: BASE_DIR / "data" / "knowledge")
    default_language: str = "te"
    default_country: str = "IN"
    default_timezone: str = "Asia/Kolkata"

    gemini_enabled: bool = True
    gemini_api_key: str = ""
    gemini_text_model: str = ""
    gemini_vision_model: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"

    groq_enabled: bool = True
    groq_api_key: str = ""
    groq_text_model: str = ""
    groq_stt_model: str = "whisper-large-v3-turbo"
    groq_base_url: str = "https://api.groq.com/openai/v1"

    hf_token: str = ""

    agrichat_enabled: bool = False
    agrichat_base_model: str = "llava-hf/llava-onevision-qwen2-7b-ov-hf"
    agrichat_adapter: str = "boudiafA/AgriChat"
    agrichat_quantization: str = "4bit"
    agrichat_colab_import_enabled: bool = True
    agrichat_remote_endpoint: str = ""

    ai_fallback_enabled: bool = True
    allow_paid_provider_fallback: bool = False

    weather_provider: str = "open-meteo"
    weather_cache_ttl_minutes: int = 60

    data_gov_in_api_key: str = ""
    agmarknet_resource_id: str = "9ef84268-d588-465a-a308-a864a43d0070"
    market_cache_ttl_hours: int = 12

    bhashini_enabled: bool = False
    bhashini_api_key: str = ""
    bhashini_user_id: str = ""
    bhashini_ulca_api_key: str = ""
    bhashini_asr_service_id: str = ""
    bhashini_nmt_service_id: str = ""
    bhashini_tts_service_id: str = ""
    bhashini_inference_url: str = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"

    stt_provider: str = "auto"
    tts_provider: str = "browser"

    max_upload_mb: int = 5
    max_image_dimension: int = 1280
    jpeg_quality: int = 82
    max_concurrent_ai_requests: int = 2
    max_context_messages: int = 12
    max_cache_entries: int = 100
    ai_request_timeout_seconds: int = 45
    enable_local_auth: bool = False
    cors_origins: List[str] = field(
        default_factory=lambda: [
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )

    def ensure_directories(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.upload_directory.mkdir(parents=True, exist_ok=True)
        self.backup_directory.mkdir(parents=True, exist_ok=True)
        self.knowledge_directory.mkdir(parents=True, exist_ok=True)


def load_settings() -> Settings:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)

    cors_raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173,http://127.0.0.1:5173",
    )
    cors_origins = [o.strip() for o in cors_raw.split(",") if o.strip()]

    app_secret = os.getenv("APP_SECRET", "").strip()
    if not app_secret:
        app_secret = secrets.token_urlsafe(32)

    s = Settings(
        app_name=os.getenv("APP_NAME", "AgriMitra AI"),
        app_env=os.getenv("APP_ENV", "local"),
        app_host=os.getenv("APP_HOST", "127.0.0.1"),
        app_port=_get_int("APP_PORT", 8000, 1),
        app_secret=app_secret,
        database_path=_get_path("DATABASE_PATH", "data/agrimitra.db"),
        upload_directory=_get_path("UPLOAD_DIRECTORY", "data/uploads"),
        backup_directory=_get_path("BACKUP_DIRECTORY", "data/backups"),
        knowledge_directory=_get_path("KNOWLEDGE_DIRECTORY", "data/knowledge"),
        default_language=os.getenv("DEFAULT_LANGUAGE", "te").strip().lower() or "te",
        default_country=os.getenv("DEFAULT_COUNTRY", "IN").strip().upper() or "IN",
        default_timezone=os.getenv("DEFAULT_TIMEZONE", "Asia/Kolkata").strip() or "Asia/Kolkata",
        gemini_enabled=_get_bool("GEMINI_ENABLED", True),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_text_model=os.getenv("GEMINI_TEXT_MODEL", "").strip(),
        gemini_vision_model=os.getenv("GEMINI_VISION_MODEL", "").strip(),
        gemini_base_url=os.getenv(
            "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
        ).rstrip("/"),
        groq_enabled=_get_bool("GROQ_ENABLED", True),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_text_model=os.getenv("GROQ_TEXT_MODEL", "").strip(),
        groq_stt_model=os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo").strip(),
        groq_base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/"),
        hf_token=os.getenv("HF_TOKEN", "").strip(),
        agrichat_enabled=_get_bool("AGRICHAT_ENABLED", False),
        agrichat_base_model=os.getenv(
            "AGRICHAT_BASE_MODEL", "llava-hf/llava-onevision-qwen2-7b-ov-hf"
        ).strip(),
        agrichat_adapter=os.getenv("AGRICHAT_ADAPTER", "boudiafA/AgriChat").strip(),
        agrichat_quantization=os.getenv("AGRICHAT_QUANTIZATION", "4bit").strip(),
        agrichat_colab_import_enabled=_get_bool("AGRICHAT_COLAB_IMPORT_ENABLED", True),
        agrichat_remote_endpoint=os.getenv("AGRICHAT_REMOTE_ENDPOINT", "").strip(),
        ai_fallback_enabled=_get_bool("AI_FALLBACK_ENABLED", True),
        allow_paid_provider_fallback=_get_bool("ALLOW_PAID_PROVIDER_FALLBACK", False),
        weather_provider=os.getenv("WEATHER_PROVIDER", "open-meteo").strip(),
        weather_cache_ttl_minutes=_get_int("WEATHER_CACHE_TTL_MINUTES", 60, 5),
        data_gov_in_api_key=os.getenv("DATA_GOV_IN_API_KEY", "").strip(),
        agmarknet_resource_id=os.getenv(
            "AGMARKNET_RESOURCE_ID", "9ef84268-d588-465a-a308-a864a43d0070"
        ).strip(),
        market_cache_ttl_hours=_get_int("MARKET_CACHE_TTL_HOURS", 12, 1),
        bhashini_enabled=_get_bool("BHASHINI_ENABLED", False),
        bhashini_api_key=os.getenv("BHASHINI_API_KEY", "").strip(),
        bhashini_user_id=os.getenv("BHASHINI_USER_ID", "").strip(),
        bhashini_ulca_api_key=os.getenv("BHASHINI_ULCA_API_KEY", "").strip(),
        bhashini_asr_service_id=os.getenv("BHASHINI_ASR_SERVICE_ID", "").strip(),
        bhashini_nmt_service_id=os.getenv("BHASHINI_NMT_SERVICE_ID", "").strip(),
        bhashini_tts_service_id=os.getenv("BHASHINI_TTS_SERVICE_ID", "").strip(),
        bhashini_inference_url=os.getenv(
            "BHASHINI_INFERENCE_URL",
            "https://dhruva-api.bhashini.gov.in/services/inference/pipeline",
        ).strip(),
        stt_provider=os.getenv("STT_PROVIDER", "auto").strip().lower(),
        tts_provider=os.getenv("TTS_PROVIDER", "browser").strip().lower(),
        max_upload_mb=_get_int("MAX_UPLOAD_MB", 5, 1),
        max_image_dimension=_get_int("MAX_IMAGE_DIMENSION", 1280, 256),
        jpeg_quality=min(95, _get_int("JPEG_QUALITY", 82, 30)),
        max_concurrent_ai_requests=_get_int("MAX_CONCURRENT_AI_REQUESTS", 2, 1),
        max_context_messages=_get_int("MAX_CONTEXT_MESSAGES", 12, 2),
        max_cache_entries=_get_int("MAX_CACHE_ENTRIES", 100, 10),
        ai_request_timeout_seconds=_get_int("AI_REQUEST_TIMEOUT_SECONDS", 45, 5),
        enable_local_auth=_get_bool("ENABLE_LOCAL_AUTH", False),
        cors_origins=cors_origins,
    )
    s.ensure_directories()
    return s


# Whitelist of keys that the Settings UI may update in the local `.env` file.
EDITABLE_ENV_KEYS = {
    "DEFAULT_LANGUAGE",
    "GEMINI_ENABLED",
    "GEMINI_API_KEY",
    "GEMINI_TEXT_MODEL",
    "GEMINI_VISION_MODEL",
    "GROQ_ENABLED",
    "GROQ_API_KEY",
    "GROQ_TEXT_MODEL",
    "GROQ_STT_MODEL",
    "HF_TOKEN",
    "AGRICHAT_ENABLED",
    "AGRICHAT_COLAB_IMPORT_ENABLED",
    "AGRICHAT_REMOTE_ENDPOINT",
    "AI_FALLBACK_ENABLED",
    "ALLOW_PAID_PROVIDER_FALLBACK",
    "DATA_GOV_IN_API_KEY",
    "BHASHINI_ENABLED",
    "BHASHINI_API_KEY",
    "BHASHINI_USER_ID",
    "BHASHINI_ULCA_API_KEY",
    "BHASHINI_ASR_SERVICE_ID",
    "BHASHINI_NMT_SERVICE_ID",
    "BHASHINI_TTS_SERVICE_ID",
    "STT_PROVIDER",
    "TTS_PROVIDER",
    "MAX_UPLOAD_MB",
    "MAX_IMAGE_DIMENSION",
    "JPEG_QUALITY",
    "ENABLE_LOCAL_AUTH",
}


def update_env_values(updates: Dict[str, str]) -> Settings:
    """Safely update whitelisted keys in the local `.env` file and reload settings."""
    filtered = {
        k: str(v).replace("\r", "").replace("\n", "")
        for k, v in updates.items()
        if k in EDITABLE_ENV_KEYS
    }
    if not ENV_PATH.exists():
        if ENV_EXAMPLE_PATH.exists():
            lines = ENV_EXAMPLE_PATH.read_text(encoding="utf-8").splitlines()
        else:
            lines = []
    else:
        lines = ENV_PATH.read_text(encoding="utf-8").splitlines()

    existing_vals = dotenv_values(ENV_PATH) if ENV_PATH.exists() else {}
    # Ensure APP_SECRET is persisted once generated
    if not existing_vals.get("APP_SECRET"):
        filtered.setdefault("APP_SECRET", secrets.token_urlsafe(32))

    seen = set()
    new_lines: List[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            new_lines.append(line)
            continue
        key = line.split("=", 1)[0].strip()
        if key in filtered:
            new_lines.append(f"{key}={filtered[key]}")
            seen.add(key)
        else:
            new_lines.append(line)

    for key, val in filtered.items():
        if key not in seen:
            new_lines.append(f"{key}={val}")

    ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    for key, val in filtered.items():
        os.environ[key] = val

    global _settings_singleton
    _settings_singleton = load_settings()
    return _settings_singleton


_settings_singleton: Settings | None = None


def get_settings() -> Settings:
    global _settings_singleton
    if _settings_singleton is None:
        _settings_singleton = load_settings()
    return _settings_singleton


def reload_settings() -> Settings:
    global _settings_singleton
    _settings_singleton = load_settings()
    return _settings_singleton
