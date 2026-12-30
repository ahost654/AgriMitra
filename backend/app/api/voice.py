"""Voice API endpoints: speech-to-text upload and optional Bhashini TTS/translation."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from ..config import get_settings
from ..providers import ProviderError
from ..services.ai_orchestrator import AIOrchestrator

router = APIRouter(prefix="/api/voice", tags=["voice"])


@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = Form(default="te"),
) -> dict[str, Any]:
    settings = get_settings()
    raw = await file.read()
    max_bytes = 10 * 1024 * 1024
    if not raw:
        raise HTTPException(status_code=400, detail="Audio file is empty.")
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail="Audio clip exceeds 10 MB limit.")
    # Audio is processed in memory and NOT saved permanently to disk
    orch = AIOrchestrator(settings)
    try:
        res = await orch.transcribe_audio(
            raw,
            filename=file.filename or "recording.webm",
            content_type=file.content_type or "audio/webm",
            language=language,
        )
        return {
            "text": res.text,
            "provider": res.provider,
            "model": res.model,
            "latency_ms": res.latency_ms,
        }
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


class TTSRequest(BaseModel):
    text: str
    language: str = "te"
    gender: str = "female"


@router.post("/synthesize")
async def synthesize_speech(req: TTSRequest) -> dict[str, Any]:
    orch = AIOrchestrator(get_settings())
    try:
        return await orch.bhashini.synthesize(req.text, source_lang=req.language, gender=req.gender)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


class TranslateRequest(BaseModel):
    text: str
    source_language: str
    target_language: str


@router.post("/translate")
async def translate_text(req: TranslateRequest) -> dict[str, Any]:
    orch = AIOrchestrator(get_settings())
    if orch.bhashini.configured:
        try:
            res = await orch.bhashini.translate(req.text, req.source_language, req.target_language)
            return {"text": res.text, "provider": res.provider, "model": res.model}
        except ProviderError:
            pass
    # Fallback to configured multilingual AI provider
    try:
        res = await orch.chat_complete(
            [
                {
                    "role": "system",
                    "content": f"Translate the following agricultural text accurately from {req.source_language} to {req.target_language}. Return ONLY the translated text.",
                },
                {"role": "user", "content": req.text},
            ],
            max_tokens=1000,
            task="translate",
        )
        return {"text": res.text, "provider": res.provider, "model": res.model}
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
