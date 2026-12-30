"""Optional Bhashini (ULCA / Dhruva) pipeline client for Indian language ASR/NMT/TTS."""

from __future__ import annotations

import base64
import time

import httpx

from ..config import Settings
from ..security import redact_secrets
from . import AIResponse, ProviderError, ProviderNotConfiguredError


class BhashiniProvider:
    name = "bhashini"

    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return bool(self.settings.bhashini_enabled and self.settings.bhashini_api_key.strip())

    def _headers(self) -> dict[str, str]:
        if not self.configured:
            raise ProviderNotConfiguredError("Bhashini is not enabled or API key is missing.", provider=self.name)
        return {
            "Authorization": self.settings.bhashini_api_key.strip(),
            "Content-Type": "application/json",
        }

    async def transcribe(self, audio_bytes: bytes, source_lang: str = "te") -> AIResponse:
        if not self.settings.bhashini_asr_service_id:
            raise ProviderNotConfiguredError("BHASHINI_ASR_SERVICE_ID is not configured.", provider=self.name)
        payload = {
            "pipelineTasks": [
                {
                    "taskType": "asr",
                    "config": {
                        "language": {"sourceLanguage": source_lang[:2]},
                        "serviceId": self.settings.bhashini_asr_service_id,
                        "audioFormat": "wav",
                        "samplingRate": 16000,
                    },
                }
            ],
            "inputData": {"audio": [{"audioContent": base64.b64encode(audio_bytes).decode("ascii")}]},
        }
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.settings.bhashini_inference_url, headers=self._headers(), json=payload)
        if resp.status_code != 200:
            raise ProviderError(f"Bhashini ASR error ({resp.status_code}): {redact_secrets(resp.text)[:250]}", provider=self.name, status_code=resp.status_code)
        data = resp.json()
        text = data.get("pipelineResponse", [{}])[0].get("output", [{}])[0].get("source", "")
        return AIResponse(text=text.strip(), provider=self.name, model=self.settings.bhashini_asr_service_id, latency_ms=int((time.perf_counter() - start) * 1000))

    async def translate(self, text: str, source_lang: str, target_lang: str) -> AIResponse:
        if not self.settings.bhashini_nmt_service_id:
            raise ProviderNotConfiguredError("BHASHINI_NMT_SERVICE_ID is not configured.", provider=self.name)
        payload = {
            "pipelineTasks": [
                {
                    "taskType": "translation",
                    "config": {
                        "language": {"sourceLanguage": source_lang[:2], "targetLanguage": target_lang[:2]},
                        "serviceId": self.settings.bhashini_nmt_service_id,
                    },
                }
            ],
            "inputData": {"input": [{"source": text}]},
        }
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.settings.bhashini_inference_url, headers=self._headers(), json=payload)
        if resp.status_code != 200:
            raise ProviderError(f"Bhashini NMT error ({resp.status_code}): {redact_secrets(resp.text)[:250]}", provider=self.name, status_code=resp.status_code)
        data = resp.json()
        translated = data.get("pipelineResponse", [{}])[0].get("output", [{}])[0].get("target", "")
        return AIResponse(text=translated.strip(), provider=self.name, model=self.settings.bhashini_nmt_service_id, latency_ms=int((time.perf_counter() - start) * 1000))

    async def synthesize(self, text: str, source_lang: str = "te", gender: str = "female") -> dict[str, str]:
        if not self.settings.bhashini_tts_service_id:
            raise ProviderNotConfiguredError("BHASHINI_TTS_SERVICE_ID is not configured.", provider=self.name)
        payload = {
            "pipelineTasks": [
                {
                    "taskType": "tts",
                    "config": {
                        "language": {"sourceLanguage": source_lang[:2]},
                        "serviceId": self.settings.bhashini_tts_service_id,
                        "gender": gender,
                    },
                }
            ],
            "inputData": {"input": [{"source": text}]},
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.settings.bhashini_inference_url, headers=self._headers(), json=payload)
        if resp.status_code != 200:
            raise ProviderError(f"Bhashini TTS error ({resp.status_code}): {redact_secrets(resp.text)[:250]}", provider=self.name, status_code=resp.status_code)
        data = resp.json()
        audio_b64 = data.get("pipelineResponse", [{}])[0].get("audio", [{}])[0].get("audioContent", "")
        return {"audio_base64": audio_b64, "mime_type": "audio/wav", "provider": self.name, "model": self.settings.bhashini_tts_service_id}
