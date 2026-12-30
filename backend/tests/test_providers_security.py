"""Tests for AI provider auto-discovery filtering, fallback, security redaction, and password hashing."""

from __future__ import annotations

import asyncio

import pytest

from backend.app.config import get_settings
from backend.app.providers import AIResponse, ProviderQuotaError
from backend.app.providers.gemini_provider import _select_best_gemini_model
from backend.app.providers.groq_provider import _select_best_text_model
from backend.app.security import (
    hash_password,
    mask_secret,
    redact_secrets,
    sanitize_fts_query,
    validate_external_url,
    verify_password,
)
from backend.app.services.ai_orchestrator import AIOrchestrator


def test_model_selection_excludes_deprecated_and_non_text():
    gem = _select_best_gemini_model(["models/gemini-2.0-flash", "models/gemini-1.5-pro", "models/gemini-4-hydrogen"])
    assert gem == "gemini-4-hydrogen"
    assert "2.0-flash" not in gem

    groq = _select_best_text_model(["whisper-large-v3-turbo", "llama-guard-3-8b", "openai/gpt-oss-120b"])
    assert groq == "openai/gpt-oss-120b"


def test_security_helpers():
    assert mask_secret("AIzaSyDummyKey1234567890") == "AIz••••890"
    assert "[REDACTED_KEY]" in redact_secrets("Error using AIzaSyDummyKey1234567890123456")
    assert "[REDACTED_KEY]" in redact_secrets("Bad gsk_abcdefghijklmnopqrstuvwxyz1234")
    h = hash_password("farmer-pass")
    assert verify_password("farmer-pass", h) is True
    assert verify_password("wrong", h) is False
    assert '"paddy"* OR "blast"*' == sanitize_fts_query("paddy: (blast) OR *")
    with pytest.raises(ValueError):
        validate_external_url("http://127.0.0.1:8080/internal")
    with pytest.raises(ValueError):
        validate_external_url("https://localhost/secret")


def test_orchestrator_fallback_groq_to_gemini(monkeypatch: pytest.MonkeyPatch):
    s = get_settings()
    s.groq_api_key = "gsk_test_mock_key_1234567890"
    s.gemini_api_key = "AIzaTestMockKey1234567890123"
    s.ai_fallback_enabled = True
    orch = AIOrchestrator(s)

    async def fail_groq(*_a, **_kw):
        raise ProviderQuotaError("429 quota exceeded", provider="groq", status_code=429)

    async def ok_gemini(*_a, **_kw):
        return AIResponse(text="Grounded fallback reply", provider="gemini", model="gemini-4-hydrogen")

    monkeypatch.setattr(orch.groq, "chat_complete", fail_groq)
    monkeypatch.setattr(orch.gemini, "generate", ok_gemini)

    res = asyncio.run(orch.chat_complete([{"role": "user", "content": "Hello"}]))
    assert res.provider == "gemini"
    assert res.text == "Grounded fallback reply"


def test_sarvam_language_provider_mapping_and_translate(monkeypatch: pytest.MonkeyPatch):
    from backend.app.providers.sarvam_provider import SarvamProvider, to_sarvam_lang

    assert to_sarvam_lang("te") == "te-IN"
    assert to_sarvam_lang("or") == "od-IN"
    assert to_sarvam_lang("auto") == "unknown"

    s = get_settings()
    s.sarvam_enabled = True
    s.sarvam_api_key = "test_sarvam_key_123456"
    prov = SarvamProvider(s)
    assert prov.configured is True

    class DummyResp:
        status_code = 200
        text = '{"translated_text": "నమస్కారం"}'

        def json(self):
            return {"translated_text": "నమస్కారం"}

    class DummyClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_a):
            return False

        async def post(self, *_a, **_kw):
            return DummyResp()

    import httpx

    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kw: DummyClient())
    res = asyncio.run(prov.translate("Hello", "en", "te"))
    assert res.provider == "sarvam"
    assert res.text == "నమస్కారం"
