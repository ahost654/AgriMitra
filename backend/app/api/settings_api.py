"""Settings, masked credential management, provider discovery, usage stats, and Colab download."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..config import EDITABLE_ENV_KEYS, NOTEBOOK_PATH, get_settings, update_env_values
from ..database import get_connection
from ..schemas import SettingsUpdateRequest
from ..security import mask_secret
from ..services.ai_orchestrator import AIOrchestrator

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _serialize_settings() -> dict[str, Any]:
    s = get_settings()
    return {
        "default_language": s.default_language,
        "default_country": s.default_country,
        "default_timezone": s.default_timezone,
        "gemini_enabled": s.gemini_enabled,
        "gemini_api_key_set": bool(s.gemini_api_key),
        "gemini_api_key_masked": mask_secret(s.gemini_api_key),
        "gemini_text_model": s.gemini_text_model,
        "gemini_vision_model": s.gemini_vision_model,
        "groq_enabled": s.groq_enabled,
        "groq_api_key_set": bool(s.groq_api_key),
        "groq_api_key_masked": mask_secret(s.groq_api_key),
        "groq_text_model": s.groq_text_model,
        "groq_stt_model": s.groq_stt_model,
        "hf_token_set": bool(s.hf_token),
        "hf_token_masked": mask_secret(s.hf_token),
        "agrichat_enabled": s.agrichat_enabled,
        "agrichat_base_model": s.agrichat_base_model,
        "agrichat_adapter": s.agrichat_adapter,
        "agrichat_quantization": s.agrichat_quantization,
        "agrichat_colab_import_enabled": s.agrichat_colab_import_enabled,
        "agrichat_remote_endpoint": s.agrichat_remote_endpoint,
        "ai_fallback_enabled": s.ai_fallback_enabled,
        "allow_paid_provider_fallback": s.allow_paid_provider_fallback,
        "data_gov_in_api_key_set": bool(s.data_gov_in_api_key),
        "data_gov_in_api_key_masked": mask_secret(s.data_gov_in_api_key),
        "sarvam_enabled": s.sarvam_enabled,
        "sarvam_api_key_set": bool(s.sarvam_api_key),
        "sarvam_api_key_masked": mask_secret(s.sarvam_api_key),
        "sarvam_stt_model": s.sarvam_stt_model,
        "sarvam_translate_model": s.sarvam_translate_model,
        "sarvam_tts_model": s.sarvam_tts_model,
        "sarvam_tts_speaker": s.sarvam_tts_speaker,
        "stt_provider": s.stt_provider,
        "tts_provider": s.tts_provider,
        "max_upload_mb": s.max_upload_mb,
        "max_image_dimension": s.max_image_dimension,
        "jpeg_quality": s.jpeg_quality,
        "enable_local_auth": s.enable_local_auth,
    }


@router.get("")
def get_settings_view() -> dict[str, Any]:
    return _serialize_settings()


@router.put("")
def update_settings_view(payload: SettingsUpdateRequest) -> dict[str, Any]:
    updates: dict[str, str] = {}
    for k, v in payload.updates.items():
        if k not in EDITABLE_ENV_KEYS:
            continue
        # Never overwrite an existing secret with a masked string or empty skip placeholder
        if isinstance(v, str) and "••••" in v:
            continue
        if isinstance(v, bool):
            updates[k] = "true" if v else "false"
        else:
            updates[k] = str(v)
    if updates:
        update_env_values(updates)
    return _serialize_settings()


@router.post("/providers/check")
async def check_providers() -> dict[str, Any]:
    s = get_settings()
    orch = AIOrchestrator(s)
    results: dict[str, Any] = {}

    # Groq
    if not orch.groq.configured:
        results["groq"] = {"status": "unconfigured", "configured": False, "enabled": s.groq_enabled, "models": [], "message": "Add GROQ_API_KEY from https://console.groq.com/keys"}
    else:
        try:
            models = await orch.groq.list_models(force=True)
            resolved = await orch.groq.resolve_text_model()
            results["groq"] = {"status": "ready", "configured": True, "enabled": s.groq_enabled, "models": models, "selected_model": resolved, "message": f"{len(models)} models discovered"}
        except Exception as exc:
            results["groq"] = {"status": "error", "configured": True, "enabled": s.groq_enabled, "models": [], "message": str(exc)}

    # Gemini
    if not orch.gemini.configured:
        results["gemini"] = {"status": "unconfigured", "configured": False, "enabled": s.gemini_enabled, "models": [], "message": "Add GEMINI_API_KEY from https://aistudio.google.com/apikey"}
    else:
        try:
            models = await orch.gemini.list_models(force=True)
            resolved = await orch.gemini.resolve_model(vision=True)
            results["gemini"] = {"status": "ready", "configured": True, "enabled": s.gemini_enabled, "models": models, "selected_model": resolved, "message": f"{len(models)} models discovered"}
        except Exception as exc:
            results["gemini"] = {"status": "error", "configured": True, "enabled": s.gemini_enabled, "models": [], "message": str(exc)}

    # Open-Meteo
    results["open-meteo"] = {"status": "ready", "configured": True, "enabled": True, "message": "No API key required for non-commercial weather queries."}

    # data.gov.in
    results["data.gov.in"] = {
        "status": "configured" if s.data_gov_in_api_key.strip() else "unconfigured",
        "configured": bool(s.data_gov_in_api_key.strip()),
        "enabled": True,
        "message": "API key set" if s.data_gov_in_api_key.strip() else "Optional; CSV import works without a key.",
    }

    # Sarvam AI (Indian-language STT / Translate / TTS)
    results["sarvam"] = {
        "status": "configured" if orch.sarvam.configured else "disabled",
        "configured": orch.sarvam.configured,
        "enabled": s.sarvam_enabled,
        "message": (
            f"Enabled ({s.sarvam_stt_model}, {s.sarvam_translate_model}, {s.sarvam_tts_model})"
            if orch.sarvam.configured
            else "Optional Sarvam AI Indian-language STT/Translate/TTS (Groq/Gemini & browser speech work without it)."
        ),
    }

    # AgriChat Colab Mode B
    results["agrichat-colab"] = {
        "status": "ready" if s.agrichat_colab_import_enabled else "disabled",
        "configured": NOTEBOOK_PATH.exists(),
        "enabled": s.agrichat_colab_import_enabled,
        "message": "Mode B JSON import ready (notebook available for download)." if NOTEBOOK_PATH.exists() else "Colab notebook file missing.",
    }

    return {"providers": results}


@router.get("/usage")
def get_usage_stats() -> dict[str, Any]:
    conn = get_connection()
    summary = [
        dict(r)
        for r in conn.execute(
            """
            SELECT provider, task, status,
                   COUNT(*) AS calls,
                   SUM(input_tokens) AS input_tokens,
                   SUM(output_tokens) AS output_tokens,
                   AVG(latency_ms) AS avg_latency_ms
            FROM ai_usage_stats
            GROUP BY provider, task, status
            ORDER BY calls DESC
            """
        ).fetchall()
    ]
    recent = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM ai_usage_stats ORDER BY id DESC LIMIT 25"
        ).fetchall()
    ]
    return {"summary": summary, "recent": recent}


@router.get("/colab-notebook")
def download_colab_notebook() -> FileResponse:
    if not NOTEBOOK_PATH.exists():
        raise HTTPException(status_code=404, detail="Colab notebook not found.")
    return FileResponse(
        path=str(NOTEBOOK_PATH),
        filename="AgriMitra_Colab.ipynb",
        media_type="application/x-ipynb+json",
    )
