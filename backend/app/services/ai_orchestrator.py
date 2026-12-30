"""Central AI provider orchestrator with concurrency limits, fallback, streaming, and honest errors."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any, AsyncIterator

from ..config import Settings
from ..database import log_ai_usage
from ..providers import AIResponse, ProviderError, ProviderNotConfiguredError
from ..providers.gemini_provider import GeminiProvider
from ..providers.groq_provider import GroqProvider
from ..providers.sarvam_provider import SarvamProvider


class AIOrchestrator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.groq = GroqProvider(settings)
        self.gemini = GeminiProvider(settings)
        self.sarvam = SarvamProvider(settings)
        self._semaphore = asyncio.Semaphore(max(1, settings.max_concurrent_ai_requests))

    def _chat_chain(self, preferred: str | None = None, has_images: bool = False) -> list[str]:
        if has_images:
            # Gemini handles multimodal vision natively
            return ["gemini"] if (self.settings.gemini_enabled and self.gemini.configured) else []
        order: list[str] = []
        if preferred in {"groq", "gemini"}:
            order.append(preferred)
        for p in ("groq", "gemini"):
            if p not in order:
                order.append(p)
        if not self.settings.ai_fallback_enabled and order:
            order = order[:1]
        active: list[str] = []
        for p in order:
            if p == "groq" and self.settings.groq_enabled and self.groq.configured:
                active.append("groq")
            elif p == "gemini" and self.settings.gemini_enabled and self.gemini.configured:
                active.append("gemini")
        return active

    async def chat_complete(
        self,
        messages: list[dict[str, Any]],
        *,
        images: list[tuple[bytes, str]] | None = None,
        preferred_provider: str | None = None,
        model: str | None = None,
        max_tokens: int = 900,
        task: str = "chat",
    ) -> AIResponse:
        chain = self._chat_chain(preferred_provider, has_images=bool(images))
        if not chain:
            msg = (
                "Gemini API key is required for image analysis. Configure GEMINI_API_KEY in Settings, or use Colab AgriChat JSON import."
                if images
                else "No AI provider is configured. Add GROQ_API_KEY and/or GEMINI_API_KEY in Settings to enable AI responses."
            )
            raise ProviderNotConfiguredError(msg, provider="orchestrator")

        async with self._semaphore:
            errors: list[str] = []
            for pname in chain:
                try:
                    if pname == "groq":
                        res = await self.groq.chat_complete(
                            messages, model=model if preferred_provider == "groq" else None, max_tokens=max_tokens
                        )
                    else:
                        res = await self.gemini.generate(
                            messages,
                            images=images,
                            model=model if preferred_provider == "gemini" else None,
                            max_tokens=max_tokens,
                        )
                    log_ai_usage(res.provider, res.model, task, "ok", res.latency_ms, res.input_tokens, res.output_tokens)
                    return res
                except ProviderError as exc:
                    log_ai_usage(pname, model or "", task, "error", error_message=str(exc))
                    errors.append(f"{pname}: {exc}")
                    continue
            raise ProviderError("All configured AI providers failed. " + " | ".join(errors), provider="orchestrator")

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        *,
        images: list[tuple[bytes, str]] | None = None,
        preferred_provider: str | None = None,
        model: str | None = None,
        max_tokens: int = 900,
    ) -> AsyncIterator[dict[str, Any]]:
        chain = self._chat_chain(preferred_provider, has_images=bool(images))
        if not chain:
            yield {
                "type": "error",
                "message": (
                    "No multimodal AI provider configured. Please add GEMINI_API_KEY in Settings."
                    if images
                    else "No AI provider configured. Add GROQ_API_KEY or GEMINI_API_KEY in Settings (or create .env)."
                ),
            }
            return

        async with self._semaphore:
            errors: list[str] = []
            for pname in chain:
                emitted_any = False
                try:
                    gen = (
                        self.groq.chat_stream(
                            messages, model=model if preferred_provider == "groq" else None, max_tokens=max_tokens
                        )
                        if pname == "groq"
                        else self.gemini.chat_stream(
                            messages,
                            images=images,
                            model=model if preferred_provider == "gemini" else None,
                            max_tokens=max_tokens,
                        )
                    )
                    async for event in gen:
                        if event.get("type") == "token":
                            emitted_any = True
                        yield event
                    log_ai_usage(pname, model or "", "chat_stream", "ok")
                    return
                except ProviderError as exc:
                    log_ai_usage(pname, model or "", "chat_stream", "error", error_message=str(exc))
                    errors.append(f"{pname}: {exc}")
                    if emitted_any:
                        yield {"type": "error", "message": f"Stream interrupted: {exc}"}
                        return
                    continue
            yield {"type": "error", "message": "All configured AI providers failed: " + " | ".join(errors)}

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        *,
        filename: str = "recording.webm",
        content_type: str = "audio/webm",
        language: str = "te",
    ) -> AIResponse:
        pref = self.settings.stt_provider
        order: list[str] = []
        if pref in {"groq", "gemini", "sarvam"}:
            order.append(pref)
        for p in ("groq", "gemini", "sarvam"):
            if p not in order:
                order.append(p)

        errors: list[str] = []
        async with self._semaphore:
            for pname in order:
                try:
                    if pname == "groq" and self.settings.groq_enabled and self.groq.configured:
                        res = await self.groq.transcribe_audio(audio_bytes, filename=filename, content_type=content_type, language=language)
                        log_ai_usage("groq", res.model, "stt", "ok", res.latency_ms)
                        return res
                    if pname == "gemini" and self.settings.gemini_enabled and self.gemini.configured:
                        res = await self.gemini.generate(
                            [
                                {
                                    "role": "user",
                                    "content": f"Transcribe this spoken audio accurately in its original language (hint: {language}). Return ONLY the transcript text without commentary.",
                                }
                            ],
                            audio=(audio_bytes, content_type),
                            max_tokens=500,
                            temperature=0.0,
                        )
                        log_ai_usage("gemini", res.model, "stt", "ok", res.latency_ms, res.input_tokens, res.output_tokens)
                        return res
                    if pname == "sarvam" and self.sarvam.configured:
                        res = await self.sarvam.transcribe(
                            audio_bytes,
                            filename=filename,
                            content_type=content_type,
                            source_lang=language,
                        )
                        log_ai_usage("sarvam", res.model, "stt", "ok", res.latency_ms)
                        return res
                except ProviderError as exc:
                    log_ai_usage(pname, "", "stt", "error", error_message=str(exc))
                    errors.append(f"{pname}: {exc}")
        raise ProviderNotConfiguredError(
            "No server STT provider available (configure GROQ_API_KEY or GEMINI_API_KEY, or use browser speech recognition). "
            + ("Errors: " + " | ".join(errors) if errors else ""),
            provider="orchestrator",
        )

    async def diagnose_crop_images(
        self,
        images: list[tuple[bytes, str]],
        *,
        question: str = "",
        crop_hint: str = "",
        language: str = "en",
    ) -> dict[str, Any]:
        if not images:
            raise ValueError("At least one crop image is required.")
        if not (self.settings.gemini_enabled and self.gemini.configured):
            raise ProviderNotConfiguredError(
                "Gemini vision API key is not configured. Add GEMINI_API_KEY in Settings, or use Mode B (Google Colab AgriChat JSON import).",
                provider="gemini",
            )
        prompt = (
            "Analyze the provided agricultural/crop image(s) carefully using Integrated Pest Management (IPM) principles.\n"
            f"Crop hint from farmer: {crop_hint or 'unknown'}.\n"
            f"Farmer question: {question or 'Identify the crop, visible symptoms, possible conditions, and practical next steps.'}\n"
            f"Reply in language code '{language}' for text values, keeping JSON keys in English.\n"
            "Rules:\n"
            "- Do NOT invent numerical confidence percentages (use ONLY low | medium | high | uncertain).\n"
            "- Do NOT claim a diagnosis is laboratory-confirmed.\n"
            "- Do NOT invent chemical pesticide dosages or unsafe mixtures.\n"
            "- Return strictly valid JSON with keys:\n"
            '{"identified_crop": "", "symptoms": [], "possible_conditions": [], "alternative_explanations": [], '
            '"qualitative_confidence": "low|medium|high|uncertain", "visible_severity": "none|mild|moderate|severe|uncertain", '
            '"supporting_evidence": "", "missing_information": [], "immediate_actions": [], "preventive_measures": [], '
            '"followup_instructions": "", "expert_confirmation_needed": true, "references": []}'
        )
        async with self._semaphore:
            res = await self.gemini.generate(
                [{"role": "user", "content": prompt}],
                images=images,
                max_tokens=1400,
                temperature=0.2,
                json_mode=True,
            )
        log_ai_usage(res.provider, res.model, "crop_doctor", "ok", res.latency_ms, res.input_tokens, res.output_tokens)
        parsed = _extract_json_object(res.text)
        parsed["_provider"] = res.provider
        parsed["_model"] = res.model
        parsed["_raw_text"] = res.text
        return parsed

    async def extract_soil_report(self, image_or_pdf: tuple[bytes, str]) -> dict[str, Any]:
        if not (self.settings.gemini_enabled and self.gemini.configured):
            raise ProviderNotConfiguredError(
                "Gemini API key is required for automatic soil report extraction. You can still enter values manually.",
                provider="gemini",
            )
        data_bytes, mime = image_or_pdf
        prompt = (
            "Extract numeric soil test values from this Soil Health Card / lab report. "
            "If a value is missing or unreadable, return null — NEVER guess. "
            "Return strictly valid JSON:\n"
            '{"lab_name": "", "sample_date": "", "ph": null, "nitrogen": null, "phosphorus": null, '
            '"potassium": null, "organic_carbon": null, "electrical_conductivity": null, "micronutrients": {}}'
        )
        async with self._semaphore:
            res = await self.gemini.generate(
                [{"role": "user", "content": prompt}],
                images=[(data_bytes, mime)],
                max_tokens=1500,
                temperature=0.0,
                json_mode=True,
            )
        log_ai_usage(res.provider, res.model, "soil_extract", "ok", res.latency_ms, res.input_tokens, res.output_tokens)
        parsed = _extract_json_object(res.text)
        parsed["_provider"] = res.provider
        parsed["_model"] = res.model
        return parsed


def _extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
        if isinstance(obj, list) and obj and isinstance(obj[0], dict):
            return obj[0]
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        try:
            obj = json.loads(match.group(0))
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    return {"supporting_evidence": cleaned}
