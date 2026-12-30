"""Optional Sarvam AI REST client for Indian-language STT, translation, and TTS."""

from __future__ import annotations

import time

import httpx

from ..config import Settings
from ..security import redact_secrets
from . import AIResponse, ProviderAuthError, ProviderError, ProviderNotConfiguredError, ProviderQuotaError

SARVAM_LANG_MAP: dict[str, str] = {
    "en": "en-IN",
    "te": "te-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "bn": "bn-IN",
    "gu": "gu-IN",
    "pa": "pa-IN",
    "or": "od-IN",
    "od": "od-IN",
}


def to_sarvam_lang(code: str) -> str:
    clean = (code or "").strip().lower()
    if clean in {"auto", "unknown", ""}:
        return "unknown"
    short = clean.split("-")[0][:2]
    return SARVAM_LANG_MAP.get(short, "en-IN")


class SarvamProvider:
    name = "sarvam"

    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return bool(self.settings.sarvam_enabled and self.settings.sarvam_api_key.strip())

    def _headers(self, *, json_body: bool = True) -> dict[str, str]:
        if not self.configured:
            raise ProviderNotConfiguredError(
                "Sarvam AI is not enabled or SARVAM_API_KEY is missing.",
                provider=self.name,
            )
        headers = {"api-subscription-key": self.settings.sarvam_api_key.strip()}
        if json_body:
            headers["Content-Type"] = "application/json"
        return headers

    def _handle_http_error(self, status_code: int, body: str) -> None:
        safe = redact_secrets(body)[:300]
        if status_code in (401, 403):
            raise ProviderAuthError(
                f"Sarvam AI authentication failed ({status_code}): {safe}",
                provider=self.name,
                status_code=status_code,
            )
        if status_code == 429:
            raise ProviderQuotaError(
                f"Sarvam AI rate limit reached (429): {safe}",
                provider=self.name,
                status_code=429,
                retryable=True,
            )
        raise ProviderError(
            f"Sarvam AI error ({status_code}): {safe}",
            provider=self.name,
            status_code=status_code,
            retryable=status_code >= 500,
        )

    async def transcribe(
        self,
        audio_bytes: bytes,
        *,
        filename: str = "recording.webm",
        content_type: str = "audio/webm",
        source_lang: str = "te",
    ) -> AIResponse:
        url = f"{self.settings.sarvam_base_url}/speech-to-text"
        model = self.settings.sarvam_stt_model.strip() or "saaras:v4"
        data_form = {
            "model": model,
            "mode": "transcribe",
            "language_code": to_sarvam_lang(source_lang),
        }
        files = {"file": (filename, audio_bytes, content_type)}
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    url,
                    headers=self._headers(json_body=False),
                    data=data_form,
                    files=files,
                )
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise ProviderError(
                f"Sarvam AI network/timeout error: {redact_secrets(str(exc))}",
                provider=self.name,
                retryable=True,
            ) from exc
        if resp.status_code != 200:
            self._handle_http_error(resp.status_code, resp.text)
        data = resp.json()
        text = str(data.get("transcript", "")).strip()
        return AIResponse(
            text=text,
            provider=self.name,
            model=model,
            latency_ms=int((time.perf_counter() - start) * 1000),
            raw=data,
        )

    async def translate(self, text: str, source_lang: str, target_lang: str) -> AIResponse:
        url = f"{self.settings.sarvam_base_url}/translate"
        model = self.settings.sarvam_translate_model.strip() or "sarvam-translate:v1"
        src = "auto" if (source_lang or "").strip().lower() in {"", "auto"} else to_sarvam_lang(source_lang)
        tgt = to_sarvam_lang(target_lang)
        payload = {
            "input": text[:2000],
            "source_language_code": src,
            "target_language_code": tgt,
            "model": model,
        }
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=self._headers(json_body=True), json=payload)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise ProviderError(
                f"Sarvam AI translate network error: {redact_secrets(str(exc))}",
                provider=self.name,
                retryable=True,
            ) from exc
        if resp.status_code != 200:
            self._handle_http_error(resp.status_code, resp.text)
        data = resp.json()
        translated = str(data.get("translated_text", "")).strip()
        return AIResponse(
            text=translated,
            provider=self.name,
            model=model,
            latency_ms=int((time.perf_counter() - start) * 1000),
            raw=data,
        )

    async def synthesize(self, text: str, source_lang: str = "te", speaker: str = "") -> dict[str, str]:
        url = f"{self.settings.sarvam_base_url}/text-to-speech"
        model = self.settings.sarvam_tts_model.strip() or "bulbul:v3"
        chosen_speaker = (speaker or self.settings.sarvam_tts_speaker or "shubh").strip()
        payload = {
            "text": text[:2500],
            "language_code": to_sarvam_lang(source_lang),
            "model": model,
            "speaker": chosen_speaker,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=self._headers(json_body=True), json=payload)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise ProviderError(
                f"Sarvam AI TTS network error: {redact_secrets(str(exc))}",
                provider=self.name,
                retryable=True,
            ) from exc
        if resp.status_code != 200:
            self._handle_http_error(resp.status_code, resp.text)
        data = resp.json()
        audios = data.get("audios") or []
        audio_b64 = str(audios[0]) if audios else ""
        return {
            "audio_base64": audio_b64,
            "mime_type": "audio/wav",
            "provider": self.name,
            "model": model,
        }
