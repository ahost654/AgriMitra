"""Soil report analysis API (multimodal extraction + manual user confirmation)."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..config import get_settings
from ..database import get_connection, transaction, utc_now_iso
from ..providers import ProviderError
from ..schemas import SoilReportUpdateRequest
from ..services.ai_orchestrator import AIOrchestrator
from ..services.image_service import load_image_bytes, process_and_store_image

router = APIRouter(prefix="/api/soil", tags=["soil"])


def _to_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    text = str(val).strip()
    if not text:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def _build_soil_recommendations(report: dict[str, Any]) -> list[str]:
    recs: list[str] = []
    ph = _to_float(report.get("ph"))
    oc = _to_float(report.get("organic_carbon"))
    ec = _to_float(report.get("electrical_conductivity"))
    n_val = _to_float(report.get("nitrogen"))
    p_val = _to_float(report.get("phosphorus"))
    k_val = _to_float(report.get("potassium"))
    if ph is not None:
        if ph < 5.5:
            recs.append("Acidic soil (pH < 5.5): consult your local KVK about agricultural lime application and acid-tolerant crops.")
        elif ph > 8.0:
            recs.append("Alkaline soil (pH > 8.0): consider gypsum assessment where sodic, organic amendments, and zinc/iron monitoring.")
        else:
            recs.append("Soil pH is near optimal for most field crops (5.5–8.0).")
    if oc is not None:
        if oc < 0.5:
            recs.append("Low Organic Carbon (<0.5%): incorporate FYM, compost, vermicompost, or green manure (sunhemp/dhaincha).")
        elif oc <= 0.75:
            recs.append("Medium Organic Carbon (0.5–0.75%): maintain soil organic matter with crop residue recycling and compost.")
        else:
            recs.append("Good Organic Carbon (>0.75%): continue balanced organic matter management.")
    if ec is not None and ec > 1.0:
        recs.append("Elevated EC (>1.0 dS/m): watch for salinity stress; improve drainage and avoid excess chemical salts.")
    if n_val is not None and n_val < 280:
        recs.append("Low available Nitrogen (<280 kg/ha): apply split nitrogen doses and consider pulse/legume rotation or green manuring.")
    if p_val is not None and p_val < 10:
        recs.append("Low available Phosphorus (<10 kg/ha): apply basal phosphorus near the root zone and consider PSB biofertilizer.")
    if k_val is not None and k_val < 108:
        recs.append("Low available Potassium (<108 kg/ha): incorporate crop residues or basal potash per Soil Health Card target yield.")
    if not recs:
        recs.append("Confirm extracted soil values against your original Soil Health Card before adjusting fertilizer doses.")
    return recs


def _hydrate(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["micronutrients"] = json.loads(d.pop("micronutrients_json", "{}") or "{}")
    d["recommendations"] = json.loads(d.pop("recommendations_json", "[]") or "[]")
    d["confirmed_by_user"] = bool(d.get("confirmed_by_user", 0))
    return d


@router.get("/reports")
def list_soil_reports() -> dict[str, Any]:
    rows = get_connection().execute("SELECT * FROM soil_reports ORDER BY created_at DESC LIMIT 50").fetchall()
    return {"reports": [_hydrate(r) for r in rows]}


@router.post("/extract")
async def extract_soil_report(
    file: UploadFile = File(...),
    farm_id: str = Form(default=""),
) -> dict[str, Any]:
    settings = get_settings()
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded soil report file is empty.")
    ctype = (file.content_type or "").lower()
    fname = (file.filename or "").lower()
    is_pdf = ctype == "application/pdf" or (ctype in {"", "application/octet-stream"} and fname.endswith(".pdf"))
    is_image = ctype.startswith("image/") or (
        ctype in {"", "application/octet-stream"} and fname.endswith((".jpg", ".jpeg", ".png", ".webp"))
    )
    image_id = None
    if is_image:
        try:
            rec = process_and_store_image(raw, settings, purpose="soil_report")
            img_bytes, mime, _ = load_image_bytes(rec["id"], settings)
            image_id = rec["id"]
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    elif is_pdf:
        if len(raw) > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f"PDF exceeds {settings.max_upload_mb} MB limit.")
        img_bytes, mime = raw, "application/pdf"
    else:
        raise HTTPException(status_code=400, detail="Upload a JPEG/PNG/WebP image or PDF soil report.")

    orch = AIOrchestrator(settings)
    try:
        extracted = await orch.extract_soil_report((img_bytes, mime))
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    normalized = {
        "lab_name": str(extracted.get("lab_name") or "").strip(),
        "sample_date": str(extracted.get("sample_date") or "").strip(),
        "ph": _to_float(extracted.get("ph")),
        "nitrogen": _to_float(extracted.get("nitrogen")),
        "phosphorus": _to_float(extracted.get("phosphorus")),
        "potassium": _to_float(extracted.get("potassium")),
        "organic_carbon": _to_float(extracted.get("organic_carbon")),
        "electrical_conductivity": _to_float(extracted.get("electrical_conductivity")),
        "micronutrients": extracted.get("micronutrients") if isinstance(extracted.get("micronutrients"), dict) else {},
    }
    rid = str(uuid.uuid4())
    recs = _build_soil_recommendations(normalized)
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO soil_reports (
                id, farm_id, image_id, lab_name, sample_date, ph, nitrogen, phosphorus, potassium,
                organic_carbon, electrical_conductivity, micronutrients_json, recommendations_json,
                confirmed_by_user, source_provider, source_model, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
            """,
            (
                rid,
                farm_id or None,
                image_id,
                normalized["lab_name"],
                normalized["sample_date"],
                normalized["ph"],
                normalized["nitrogen"],
                normalized["phosphorus"],
                normalized["potassium"],
                normalized["organic_carbon"],
                normalized["electrical_conductivity"],
                json.dumps(normalized["micronutrients"], ensure_ascii=False),
                json.dumps(recs, ensure_ascii=False),
                extracted.get("_provider", "gemini"),
                extracted.get("_model", ""),
                utc_now_iso(),
            ),
        )
    row = get_connection().execute("SELECT * FROM soil_reports WHERE id = ?", (rid,)).fetchone()
    return {"report": _hydrate(row), "message": "Please verify and confirm the extracted values before relying on recommendations."}


@router.post("/reports")
def create_manual_report(req: SoilReportUpdateRequest) -> dict[str, Any]:
    rid = str(uuid.uuid4())
    data = req.model_dump()
    recs = _build_soil_recommendations(data)
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO soil_reports (
                id, lab_name, sample_date, ph, nitrogen, phosphorus, potassium,
                organic_carbon, electrical_conductivity, micronutrients_json, recommendations_json,
                confirmed_by_user, source_provider, source_model, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'manual', 'user-entry', ?)
            """,
            (
                rid,
                req.lab_name or "",
                req.sample_date or "",
                req.ph,
                req.nitrogen,
                req.phosphorus,
                req.potassium,
                req.organic_carbon,
                req.electrical_conductivity,
                json.dumps(req.micronutrients or {}),
                json.dumps(recs),
                utc_now_iso(),
            ),
        )
    row = get_connection().execute("SELECT * FROM soil_reports WHERE id = ?", (rid,)).fetchone()
    return {"report": _hydrate(row)}


@router.put("/reports/{report_id}")
def update_soil_report(report_id: str, req: SoilReportUpdateRequest) -> dict[str, Any]:
    conn = get_connection()
    existing = conn.execute("SELECT * FROM soil_reports WHERE id = ?", (report_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="Soil report not found.")
    merged = dict(existing)
    for k in ("lab_name", "sample_date", "ph", "nitrogen", "phosphorus", "potassium", "organic_carbon", "electrical_conductivity"):
        val = getattr(req, k)
        if val is not None:
            merged[k] = val
    micros = req.micronutrients if req.micronutrients is not None else json.loads(merged.get("micronutrients_json") or "{}")
    recs = _build_soil_recommendations(merged)
    with transaction() as tconn:
        tconn.execute(
            """
            UPDATE soil_reports SET
                lab_name = ?, sample_date = ?, ph = ?, nitrogen = ?, phosphorus = ?, potassium = ?,
                organic_carbon = ?, electrical_conductivity = ?, micronutrients_json = ?,
                recommendations_json = ?, confirmed_by_user = ?
            WHERE id = ?
            """,
            (
                merged["lab_name"], merged["sample_date"], merged["ph"], merged["nitrogen"],
                merged["phosphorus"], merged["potassium"], merged["organic_carbon"],
                merged["electrical_conductivity"], json.dumps(micros), json.dumps(recs),
                1 if req.confirmed_by_user else 0, report_id,
            ),
        )
    row = conn.execute("SELECT * FROM soil_reports WHERE id = ?", (report_id,)).fetchone()
    return {"report": _hydrate(row)}


@router.delete("/reports/{report_id}")
def delete_soil_report(report_id: str) -> dict[str, Any]:
    with transaction() as conn:
        cur = conn.execute("DELETE FROM soil_reports WHERE id = ?", (report_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Soil report not found.")
    return {"deleted": True}
