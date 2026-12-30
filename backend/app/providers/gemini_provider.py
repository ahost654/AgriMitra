"""Google Gemini REST API provider (vision, fallback chat, audio understanding, soil OCR).

Uses direct REST calls over `httpx` — no heavy SDK required.
Auto-discovers active models via `GET /v1beta/models` and excludes shut-down 2.0-flash IDs.
"""

from __future__ import annotations

import asyncio
import base64
import json
import time
from typing import Any, AsyncIterator

import httpx

from ..config import Settings
from ..security import redact_secrets
from . import AIResponse, ProviderAuthError, ProviderError, ProviderNotConfiguredError, ProviderQuotaError

DEPRECATED_SUBSTRINGS = ("gemini-1.0", "gemini-1.5", "gemini-2.0-flash", "vision", "embedding", "aqa", "imagen", "veo")


def _select_best_gemini_model(model_names: list[str]) -> str:
    usable = []
    for full_name in model_names:
        short = full_name.replace("models/", "")
        low = short.lower()
        if any(bad in low for bad in DEPRECATED_SUBSTRINGS):
            continue
        if "gemini" not in low:
            continue
        usable.append(short)
    if not usable:
        return ""
    # Prefer fast efficiency/flash models suitable for free-tier low-latency use
    for kw in ("hydrogen", "flash-lite", "flash-latest", "flash", "helium", "pro"):
        matches = sorted([m for m in usable if kw in m.lower()], reverse=True)
        if matches:
            return matches[0]
    return sorted(usable, reverse=True)[0]


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings):
        self.settings = settings
        self._cached_models: list[str] = []
        self._models_fetched_at: float = 0.0

    @property
    def configured(self) -> bool:
        return bool(self.settings.gemini_api_key.strip())

    def _handle_http_error(self, status_code: int, body: str) -> None:
        safe = redact_secrets(body)[:300]
        if status_code in (401, 403):
            raise ProviderAuthError(f"Gemini authentication failed ({status_code}): {safe}", provider=self.name, status_code=status_code)
        if status_code == 429:
            raise ProviderQuotaError(f"Gemini rate limit / free-tier quota reached (429): {safe}", provider=self.name, status_code=429, retryable=True)
        if status_code >= 500:
            raise ProviderError(f"Gemini service error ({status_code}): {safe}", provider=self.name, status_code=status_code, retryable=True)
        raise ProviderError(f"Gemini API error ({status_code}): {safe}", provider=self.name, status_code=status_code)

    async def list_models(self, force: bool = False) -> list[str]:
        if not self.configured:
            return []
        if not force and self._cached_models and (time.time() - self._models_fetched_at) < 3600:
            return self._cached_models
        url = f"{self.settings.gemini_base_url}/models"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers={"x-goog-api-key": self.settings.gemini_api_key.strip()})
        if resp.status_code != 200:
            self._handle_http_error(resp.status_code, resp.text)
        data = resp.json()
        models = []
        for item in data.get("models", []):
            methods = item.get("supportedGenerationMethods", [])
            if "generateContent" in methods:
                short = item.get("name", "").replace("models/", "")
                if short and not any(bad in short.lower() for bad in DEPRECATED_SUBSTRINGS):
                    models.append(short)
        models.sort(reverse=True)
        self._cached_models = models
        self._models_fetched_at = time.time()
        return models

    async def resolve_model(self, *, vision: bool = False, override: str | None = None) -> str:
        if override and override.strip():
            return override.strip().replace("models/", "")
        configured = self.settings.gemini_vision_model if vision else self.settings.gemini_text_model
        if configured.strip():
            return configured.strip().replace("models/", "")
        if not vision and self.settings.gemini_vision_model.strip():
            return self.settings.gemini_vision_model.strip().replace("models/", "")
        models = await self.list_models()
        chosen = _select_best_gemini_model(models)
        if not chosen:
            raise ProviderError("No usable active Gemini model discovered for this API key.", provider=self.name)
        return chosen

    def _build_payload(
        self,
        messages: list[dict[str, Any]],
        *,
        images: list[tuple[bytes, str]] | None = None,
        audio: tuple[bytes, str] | None = None,
        max_tokens: int = 900,
        temperature: float = 0.3,
        json_mode: bool = False,
    ) -> dict[str, Any]:
        system_texts: list[str] = []
        contents: list[dict[str, Any]] = []
        for msg in messages:
            role = msg.get("role", "user")
            text = str(msg.get("content", ""))
            if role == "system":
                system_texts.append(text)
                continue
            gemini_role = "model" if role == "assistant" else "user"
            contents.append({"role": gemini_role, "parts": [{"text": text}]})

        if not contents:
            contents.append({"role": "user", "parts": [{"text": "Hello"}]})

        # Attach images / audio to the final user message
        last_parts = contents[-1]["parts"]
        if images:
            for img_bytes, mime in images:
                last_parts.append(
                    {
                        "inline_data": {
                            "mime_type": mime,
                            "data": base64.b64encode(img_bytes).decode("ascii"),
                        }
                    }
                )
        if audio:
            audio_bytes, mime = audio
            last_parts.append(
                {
                    "inline_data": {
                        "mime_type": mime,
                        "data": base64.b64encode(audio_bytes).decode("ascii"),
                    }
                }
            )

        gen_cfg: dict[str, Any] = {
            "maxOutputTokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": gen_cfg,
        }
        if system_texts:
            payload["system_instruction"] = {"parts": [{"text": "\n\n".join(system_texts)}]}
        return payload

    def _extract_text(self, data: dict[str, Any]) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()

    async def generate(
        self,
        messages: list[dict[str, Any]],
        *,
        images: list[tuple[bytes, str]] | None = None,
        audio: tuple[bytes, str] | None = None,
        model: str | None = None,
        max_tokens: int = 900,
        temperature: float = 0.3,
        json_mode: bool = False,
    ) -> AIResponse:
        if not self.configured:
            raise ProviderNotConfiguredError("Gemini API key is not configured.", provider=self.name)
        resolved = await self.resolve_model(vision=bool(images), override=model)
        url = f"{self.settings.gemini_base_url}/models/{resolved}:generateContent"
        payload = self._build_payload(
            messages,
            images=images,
            audio=audio,
            max_tokens=max_tokens,
            temperature=temperature,
            json_mode=json_mode,
        )
        headers = {
            "x-goog-api-key": self.settings.gemini_api_key.strip(),
            "Content-Type": "application/json",
        }
        start = time.perf_counter()
        last_err: Exception | None = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=float(self.settings.ai_request_timeout_seconds)) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code != 200:
                    self._handle_http_error(resp.status_code, resp.text)
                data = resp.json()
                usage = data.get("usageMetadata") or {}
                return AIResponse(
                    text=self._extract_text(data),
                    provider=self.name,
                    model=resolved,
                    input_tokens=int(usage.get("promptTokenCount", 0)),
                    output_tokens=int(usage.get("candidatesTokenCount", 0)),
                    latency_ms=int((time.perf_counter() - start) * 1000),
                    raw=data,
                )
            except ProviderError as exc:
                last_err = exc
                if not exc.retryable or attempt == 1:
                    raise
                await asyncio.sleep(0.8 * (attempt + 1))
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = ProviderError(f"Gemini network/timeout error: {redact_secrets(str(exc))}", provider=self.name, retryable=True)
                if attempt == 1:
                    raise last_err
                await asyncio.sleep(0.8)
        raise last_err or ProviderError("Gemini request failed.", provider=self.name)

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        *,
        images: list[tuple[bytes, str]] | None = None,
        model: str | None = None,
        max_tokens: int = 900,
        temperature: float = 0.3,
    ) -> AsyncIterator[dict[str, Any]]:
        if not self.configured:
            raise ProviderNotConfiguredError("Gemini API key is not configured.", provider=self.name)
        resolved = await self.resolve_model(vision=bool(images), override=model)
        url = f"{self.settings.gemini_base_url}/models/{resolved}:streamGenerateContent?alt=sse"
        payload = self._build_payload(messages, images=images, max_tokens=max_tokens, temperature=temperature)
        headers = {
            "x-goog-api-key": self.settings.gemini_api_key.strip(),
            "Content-Type": "application/json",
        }
        yield {"type": "meta", "provider": self.name, "model": resolved}
        async with httpx.AsyncClient(timeout=float(self.settings.ai_request_timeout_seconds)) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", errors="ignore")
                    self._handle_http_error(resp.status_code, body)
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if not raw or raw == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    text = self._extract_text(chunk)
                    if text:
                        yield {"type": "token", "text": text}
