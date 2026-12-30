"""Groq Cloud REST provider (primary fast text chat + Whisper STT).

Uses lightweight async `httpx` with zero heavy SDKs.
Supports live `/models` discovery so deprecated model IDs are never hardcoded.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, AsyncIterator

import httpx

from ..config import Settings
from ..security import redact_secrets
from . import AIResponse, ProviderAuthError, ProviderError, ProviderNotConfiguredError, ProviderQuotaError

# Avoid known deprecated/retired models during auto-selection
PREFERRED_TEXT_KEYWORDS = ("gpt-oss", "qwen", "llama-3.3", "llama-4", "llama-3.1", "mixtral", "gemma")
EXCLUDED_TEXT_KEYWORDS = ("whisper", "guard", "tts", "orpheus", "playai", "embed", "rerank")


def _select_best_text_model(model_ids: list[str]) -> str:
    candidates = [
        m for m in model_ids
        if not any(bad in m.lower() for bad in EXCLUDED_TEXT_KEYWORDS)
    ]
    if not candidates:
        return ""
    for kw in PREFERRED_TEXT_KEYWORDS:
        matches = sorted([m for m in candidates if kw in m.lower()], reverse=True)
        if matches:
            return matches[0]
    return sorted(candidates)[0]


class GroqProvider:
    name = "groq"

    def __init__(self, settings: Settings):
        self.settings = settings
        self._cached_models: list[str] = []
        self._models_fetched_at: float = 0.0

    @property
    def configured(self) -> bool:
        return bool(self.settings.groq_api_key.strip())

    def _headers(self) -> dict[str, str]:
        if not self.configured:
            raise ProviderNotConfiguredError("Groq API key is not configured.", provider=self.name)
        return {
            "Authorization": f"Bearer {self.settings.groq_api_key.strip()}",
            "Content-Type": "application/json",
        }

    def _handle_http_error(self, status_code: int, body: str) -> None:
        safe = redact_secrets(body)[:300]
        if status_code in (401, 403):
            raise ProviderAuthError(f"Groq authentication failed ({status_code}): {safe}", provider=self.name, status_code=status_code)
        if status_code == 429:
            raise ProviderQuotaError(f"Groq rate limit / free-tier quota reached (429): {safe}", provider=self.name, status_code=429, retryable=True)
        if status_code >= 500:
            raise ProviderError(f"Groq service error ({status_code}): {safe}", provider=self.name, status_code=status_code, retryable=True)
        raise ProviderError(f"Groq API error ({status_code}): {safe}", provider=self.name, status_code=status_code)

    async def list_models(self, force: bool = False) -> list[str]:
        if not self.configured:
            return []
        if not force and self._cached_models and (time.time() - self._models_fetched_at) < 3600:
            return self._cached_models
        url = f"{self.settings.groq_base_url}/models"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers={"Authorization": f"Bearer {self.settings.groq_api_key.strip()}"})
        if resp.status_code != 200:
            self._handle_http_error(resp.status_code, resp.text)
        data = resp.json()
        models = sorted(item["id"] for item in data.get("data", []) if isinstance(item, dict) and item.get("id"))
        self._cached_models = models
        self._models_fetched_at = time.time()
        return models

    async def resolve_text_model(self, override: str | None = None) -> str:
        if override and override.strip():
            return override.strip()
        if self.settings.groq_text_model.strip():
            return self.settings.groq_text_model.strip()
        models = await self.list_models()
        chosen = _select_best_text_model(models)
        if not chosen:
            raise ProviderError("No usable Groq text model discovered for this API key.", provider=self.name)
        return chosen

    async def chat_complete(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        max_tokens: int = 900,
        temperature: float = 0.3,
    ) -> AIResponse:
        resolved = await self.resolve_text_model(model)
        url = f"{self.settings.groq_base_url}/chat/completions"
        payload = {
            "model": resolved,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }
        start = time.perf_counter()
        last_err: Exception | None = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=float(self.settings.ai_request_timeout_seconds)) as client:
                    resp = await client.post(url, headers=self._headers(), json=payload)
                if resp.status_code != 200:
                    self._handle_http_error(resp.status_code, resp.text)
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                usage = data.get("usage") or {}
                return AIResponse(
                    text=text,
                    provider=self.name,
                    model=data.get("model", resolved),
                    input_tokens=int(usage.get("prompt_tokens", 0)),
                    output_tokens=int(usage.get("completion_tokens", 0)),
                    latency_ms=int((time.perf_counter() - start) * 1000),
                    raw=data,
                )
            except ProviderError as exc:
                last_err = exc
                if not exc.retryable or attempt == 1:
                    raise
                await asyncio.sleep(0.8 * (attempt + 1))
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = ProviderError(f"Groq network/timeout error: {redact_secrets(str(exc))}", provider=self.name, retryable=True)
                if attempt == 1:
                    raise last_err
                await asyncio.sleep(0.8)
        raise last_err or ProviderError("Groq request failed.", provider=self.name)

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        max_tokens: int = 900,
        temperature: float = 0.3,
    ) -> AsyncIterator[dict[str, Any]]:
        resolved = await self.resolve_text_model(model)
        url = f"{self.settings.groq_base_url}/chat/completions"
        payload = {
            "model": resolved,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }
        yield {"type": "meta", "provider": self.name, "model": resolved}
        async with httpx.AsyncClient(timeout=float(self.settings.ai_request_timeout_seconds)) as client:
            async with client.stream("POST", url, headers=self._headers(), json=payload) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", errors="ignore")
                    self._handle_http_error(resp.status_code, body)
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    chunk_str = line[5:].strip()
                    if chunk_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(chunk_str)
                    except json.JSONDecodeError:
                        continue
                    delta = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                    if delta:
                        yield {"type": "token", "text": delta}

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
        language: str = "",
    ) -> AIResponse:
        if not self.configured:
            raise ProviderNotConfiguredError("Groq API key is not configured.", provider=self.name)
        model = self.settings.groq_stt_model.strip() or "whisper-large-v3-turbo"
        url = f"{self.settings.groq_base_url}/audio/transcriptions"
        data_form: dict[str, str] = {"model": model, "response_format": "json"}
        if language and language.lower() not in {"auto", ""}:
            # Groq Whisper uses ISO-639-1 2-letter code
            data_form["language"] = language.lower()[:2]
        files = {"file": (filename, audio_bytes, content_type)}
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=float(self.settings.ai_request_timeout_seconds)) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {self.settings.groq_api_key.strip()}"},
                data=data_form,
                files=files,
            )
        if resp.status_code != 200:
            self._handle_http_error(resp.status_code, resp.text)
        payload = resp.json()
        return AIResponse(
            text=payload.get("text", "").strip(),
            provider=self.name,
            model=model,
            latency_ms=int((time.perf_counter() - start) * 1000),
            raw=payload,
        )
