"""Base provider types and error hierarchy for AgriMitra AI."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class ProviderError(Exception):
    """Base error raised by external AI/data providers."""

    def __init__(self, message: str, provider: str = "", status_code: int = 0, retryable: bool = False):
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code
        self.retryable = retryable


class ProviderNotConfiguredError(ProviderError):
    pass


class ProviderQuotaError(ProviderError):
    pass


class ProviderAuthError(ProviderError):
    pass


@dataclass
class AIResponse:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class ProviderHealth:
    provider: str
    configured: bool
    enabled: bool
    status: str  # ready | unconfigured | error | disabled
    message: str = ""
    models: list[str] = field(default_factory=list)
    selected_model: str = ""
