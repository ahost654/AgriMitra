"""AgriChat experimental Google Colab integration provider (Mode B JSON import + extensible Mode C).

Google Colab Free Tier is NOT a guaranteed permanent inference server and prohibits
unauthorized tunneling, persistent web hosting, and keep-alive bypasses.
Therefore:
- Mode A (default): Normal app works via Gemini/Groq without Colab.
- Mode B (supported): User runs `notebooks/AgriMitra_Colab.ipynb`, exports JSON, imports here.
- Mode C (optional interface only): Disabled unless user configures a compliant remote endpoint.
"""

from __future__ import annotations

from typing import Any

import httpx

from ..config import Settings
from ..schemas import AgriChatImportPayload
from ..security import validate_external_url
from . import ProviderError, ProviderNotConfiguredError


def normalize_agrichat_import(payload: AgriChatImportPayload) -> dict[str, Any]:
    """Normalize and validate an imported Colab AgriChat JSON result."""
    possible_conditions: list[str] = []
    for item in payload.possible_conditions:
        if isinstance(item, str):
            possible_conditions.append(item.strip())
        elif isinstance(item, dict):
            name = str(item.get("name") or item.get("condition") or "").strip()
            reason = str(item.get("reason") or item.get("description") or "").strip()
            possible_conditions.append(f"{name}: {reason}".strip(": ") if reason else name)

    references: list[dict[str, str]] = []
    for ref in payload.references:
        if isinstance(ref, str):
            references.append({"title": ref, "url": ""})
        elif isinstance(ref, dict):
            references.append({"title": str(ref.get("title", "")), "url": str(ref.get("url", ""))})

    qual = payload.qualitative_confidence.strip().lower()
    if qual not in {"low", "medium", "high", "uncertain"}:
        qual = "uncertain"

    severity = payload.visible_severity.strip().lower()
    if severity not in {"none", "mild", "moderate", "severe", "uncertain"}:
        severity = "uncertain"

    return {
        "source_mode": "colab-import",
        "provider": "agrichat-colab",
        "model": f"{payload.model} (base: {payload.base_model})",
        "crop_name": payload.crop_name or payload.identified_crop or "Unknown",
        "identified_crop": payload.identified_crop or payload.crop_name or "Unknown",
        "question": payload.question or "",
        "symptoms": [s.strip() for s in payload.symptoms if s.strip()],
        "possible_conditions": [c for c in possible_conditions if c],
        "alternative_explanations": [a.strip() for a in payload.alternative_explanations if a.strip()],
        "qualitative_confidence": qual,
        "visible_severity": severity,
        "supporting_evidence": payload.supporting_evidence or (payload.raw_output or "")[:800],
        "missing_information": [m.strip() for m in payload.missing_information if m.strip()],
        "immediate_actions": [a.strip() for a in payload.immediate_actions if a.strip()],
        "preventive_measures": [p.strip() for p in payload.preventive_measures if p.strip()],
        "followup_instructions": payload.followup_instructions
        or "Compare new photos after 5–7 days and confirm with your local KVK/agriculture officer.",
        "expert_confirmation_needed": bool(payload.expert_confirmation_needed),
        "references": references,
        "raw_response": payload.model_dump(),
        "language": payload.language or "en",
        "farm_id": payload.farm_id,
        "image_ids": payload.image_ids,
    }


class AgriChatRemoteAdapter:
    """Extensible Mode C adapter (disabled by default; requires compliant remote host)."""

    name = "agrichat-remote"

    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return bool(self.settings.agrichat_enabled and self.settings.agrichat_remote_endpoint.strip())

    async def analyze_image(self, image_bytes: bytes, question: str) -> dict[str, Any]:
        if not self.configured:
            raise ProviderNotConfiguredError(
                "Direct remote AgriChat inference is disabled. Use Mode B (Google Colab JSON import) or Gemini vision.",
                provider=self.name,
            )
        endpoint = validate_external_url(self.settings.agrichat_remote_endpoint)
        files = {"image": ("crop.jpg", image_bytes, "image/jpeg")}
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(endpoint, data={"question": question}, files=files)
        if resp.status_code != 200:
            raise ProviderError(f"AgriChat remote endpoint returned HTTP {resp.status_code}", provider=self.name, status_code=resp.status_code)
        return resp.json()
