"""Crop Doctor API: image uploads, multimodal diagnosis, Colab AgriChat JSON import, report history."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile

from ..config import get_settings
from ..database import get_connection, transaction, utc_now_iso
from ..providers import ProviderError
from ..providers.agrichat_colab_provider import normalize_agrichat_import
from ..schemas import AgriChatImportPayload
from ..services.ai_orchestrator import AIOrchestrator
from ..services.image_service import load_image_bytes, process_and_store_image

router = APIRouter(prefix="/api", tags=["crop-doctor"])


@router.post("/images/upload")
async def upload_image(
    file: UploadFile = File(...),
    purpose: str = Form(default="general"),
) -> dict[str, Any]:
    raw = await file.read()
    try:
        record = process_and_store_image(raw, get_settings(), purpose=purpose)
        return {"image": record}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/images/{image_id}")
def serve_image(image_id: str) -> Response:
    try:
        data, mime, _ = load_image_bytes(image_id, get_settings())
        return Response(content=data, media_type=mime, headers={"Cache-Control": "private, max-age=86400"})
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found.")


def _save_diagnosis_report(data: dict[str, Any]) -> dict[str, Any]:
    report_id = str(uuid.uuid4())
    now = utc_now_iso()
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO diagnosis_reports (
                id, farm_id, crop_name, question, source_mode, provider, model,
                identified_crop, symptoms_json, possible_conditions_json, alternative_explanations_json,
                qualitative_confidence, visible_severity, supporting_evidence, missing_information_json,
                immediate_actions_json, preventive_measures_json, followup_instructions,
                expert_confirmation_needed, references_json, image_ids_json, raw_response_json,
                language, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report_id,
                data.get("farm_id"),
                data.get("crop_name", ""),
                data.get("question", ""),
                data.get("source_mode", "api"),
                data.get("provider", ""),
                data.get("model", ""),
                data.get("identified_crop", "Unknown"),
                json.dumps(data.get("symptoms", []), ensure_ascii=False),
                json.dumps(data.get("possible_conditions", []), ensure_ascii=False),
                json.dumps(data.get("alternative_explanations", []), ensure_ascii=False),
                data.get("qualitative_confidence", "uncertain"),
                data.get("visible_severity", "uncertain"),
                data.get("supporting_evidence", ""),
                json.dumps(data.get("missing_information", []), ensure_ascii=False),
                json.dumps(data.get("immediate_actions", []), ensure_ascii=False),
                json.dumps(data.get("preventive_measures", []), ensure_ascii=False),
                data.get("followup_instructions", ""),
                1 if data.get("expert_confirmation_needed", True) else 0,
                json.dumps(data.get("references", []), ensure_ascii=False),
                json.dumps(data.get("image_ids", [])),
                json.dumps(data.get("raw_response", {}), ensure_ascii=False),
                data.get("language", "en"),
                now,
            ),
        )
    return _hydrate_report(get_connection().execute("SELECT * FROM diagnosis_reports WHERE id = ?", (report_id,)).fetchone())


def _hydrate_report(row: Any) -> dict[str, Any]:
    d = dict(row)
    for k in (
        "symptoms",
        "possible_conditions",
        "alternative_explanations",
        "missing_information",
        "immediate_actions",
        "preventive_measures",
        "references",
        "image_ids",
        "raw_response",
    ):
        d[k] = json.loads(d.pop(f"{k}_json", "[]" if k != "raw_response" else "{}") or ("[]" if k != "raw_response" else "{}"))
    d["expert_confirmation_needed"] = bool(d.get("expert_confirmation_needed", 1))
    return d


@router.post("/crop-doctor/analyze")
async def analyze_crop(
    files: list[UploadFile] = File(...),
    question: str = Form(default=""),
    crop_hint: str = Form(default=""),
    language: str = Form(default="en"),
    farm_id: str = Form(default=""),
) -> dict[str, Any]:
    settings = get_settings()
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one crop image.")
    stored_ids: list[str] = []
    images_for_ai: list[tuple[bytes, str]] = []
    for f in files[:4]:
        raw = await f.read()
        try:
            rec = process_and_store_image(raw, settings, purpose="crop_doctor")
            img_bytes, mime, _ = load_image_bytes(rec["id"], settings)
            stored_ids.append(rec["id"])
            images_for_ai.append((img_bytes, mime))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    orch = AIOrchestrator(settings)
    try:
        parsed = await orch.diagnose_crop_images(
            images_for_ai, question=question, crop_hint=crop_hint, language=language
        )
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    report = _save_diagnosis_report(
        {
            "farm_id": farm_id or None,
            "crop_name": crop_hint or parsed.get("identified_crop", ""),
            "question": question,
            "source_mode": "api",
            "provider": parsed.get("_provider", "gemini"),
            "model": parsed.get("_model", ""),
            "identified_crop": parsed.get("identified_crop", crop_hint or "Unknown"),
            "symptoms": parsed.get("symptoms") or [],
            "possible_conditions": parsed.get("possible_conditions") or [],
            "alternative_explanations": parsed.get("alternative_explanations") or [],
            "qualitative_confidence": parsed.get("qualitative_confidence", "uncertain"),
            "visible_severity": parsed.get("visible_severity", "uncertain"),
            "supporting_evidence": parsed.get("supporting_evidence", ""),
            "missing_information": parsed.get("missing_information") or [],
            "immediate_actions": parsed.get("immediate_actions") or [],
            "preventive_measures": parsed.get("preventive_measures") or [],
            "followup_instructions": parsed.get("followup_instructions", ""),
            "expert_confirmation_needed": parsed.get("expert_confirmation_needed", True),
            "references": parsed.get("references") or [],
            "image_ids": stored_ids,
            "raw_response": parsed,
            "language": language,
        }
    )
    return {"report": report}


@router.post("/crop-doctor/import-colab")
def import_colab_result(payload: AgriChatImportPayload) -> dict[str, Any]:
    s = get_settings()
    if not s.agrichat_colab_import_enabled:
        raise HTTPException(status_code=403, detail="Colab AgriChat result import is disabled in Settings.")
    normalized = normalize_agrichat_import(payload)
    report = _save_diagnosis_report(normalized)
    return {"report": report, "mode": "Mode B (Manual JSON import from Google Colab AgriChat notebook)"}


@router.get("/crop-doctor/reports")
def list_reports() -> dict[str, Any]:
    rows = get_connection().execute("SELECT * FROM diagnosis_reports ORDER BY created_at DESC LIMIT 50").fetchall()
    return {"reports": [_hydrate_report(r) for r in rows]}


@router.get("/crop-doctor/reports/{report_id}")
def get_report(report_id: str) -> dict[str, Any]:
    row = get_connection().execute("SELECT * FROM diagnosis_reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found.")
    return {"report": _hydrate_report(row)}


@router.delete("/crop-doctor/reports/{report_id}")
def delete_report(report_id: str) -> dict[str, Any]:
    with transaction() as conn:
        cur = conn.execute("DELETE FROM diagnosis_reports WHERE id = ?", (report_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Report not found.")
    return {"deleted": True}
