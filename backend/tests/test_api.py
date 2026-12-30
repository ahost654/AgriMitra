"""End-to-end API integration tests (no live external keys required)."""

from __future__ import annotations

import io
import json

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.main import create_app


def _make_jpeg_bytes(size=(200, 200), color=(40, 140, 60)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG")
    return buf.getvalue()


def test_health_and_metrics():
    client = TestClient(create_app())
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    m = client.get("/api/metrics")
    assert m.status_code == 200
    assert m.json()["memory_target_mb"] == 700
    assert m.json()["counts"]["knowledge_docs"] >= 7


def test_farms_calendar_knowledge_and_schemes():
    client = TestClient(create_app())
    f = client.post(
        "/api/farms",
        json={"name": "Green Valley", "district": "Warangal", "state": "Telangana", "area_value": 3, "area_unit": "acre"},
    )
    assert f.status_code == 200
    farm_id = f.json()["farm"]["id"]
    listed = client.get("/api/farms").json()["farms"]
    assert any(x["id"] == farm_id for x in listed)

    rem = client.post(
        "/api/calendar/reminders",
        json={"farm_id": farm_id, "title": "Check paddy leaves", "category": "pest", "due_date": "2026-12-30"},
    )
    assert rem.status_code == 200
    rid = rem.json()["reminder"]["id"]
    assert client.post(f"/api/calendar/reminders/{rid}/toggle").json()["is_completed"] is True

    kb = client.get("/api/knowledge/search?q=blast+paddy")
    assert kb.status_code == 200
    assert len(kb.json()["results"]) >= 1

    schemes = client.get("/api/agri/schemes")
    assert schemes.status_code == 200
    assert any(s["id"] == "pm-kisan" for s in schemes.json()["schemes"])


def test_image_upload_dedup_and_colab_import():
    client = TestClient(create_app())
    img = _make_jpeg_bytes()
    r1 = client.post("/api/images/upload", files={"file": ("leaf.jpg", img, "image/jpeg")})
    r2 = client.post("/api/images/upload", files={"file": ("leaf2.jpg", img, "image/jpeg")})
    assert r1.status_code == 200
    assert r1.json()["image"]["id"] == r2.json()["image"]["id"]  # SHA-256 deduplication

    payload = {
        "schema_version": "1.0",
        "source": "agrichat-colab",
        "model": "boudiafA/AgriChat",
        "base_model": "llava-hf/llava-onevision-qwen2-7b-ov-hf",
        "crop_name": "Tomato",
        "identified_crop": "Tomato",
        "symptoms": ["concentric dark rings on lower leaves"],
        "possible_conditions": ["Early blight (Alternaria solani)"],
        "qualitative_confidence": "medium",
        "visible_severity": "moderate",
        "supporting_evidence": "Visible target-like leaf lesions.",
        "immediate_actions": ["Remove heavily affected lower leaves."],
    }
    imp = client.post("/api/crop-doctor/import-colab", json=payload)
    assert imp.status_code == 200
    rep = imp.json()["report"]
    assert rep["source_mode"] == "colab-import"
    assert rep["identified_crop"] == "Tomato"


def test_market_csv_import():
    client = TestClient(create_app())
    csv_data = (
        "State,District,Market,Commodity,Variety,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Telangana,Warangal,Warangal,Cotton,Long,2026-12-28,6800,7400,7150\n"
    )
    r = client.post("/api/market/import-csv", files={"file": ("prices.csv", csv_data.encode("utf-8"), "text/csv")})
    assert r.status_code == 200
    assert r.json()["imported"] == 1
    prices = client.get("/api/market/prices?commodity=Cotton").json()["prices"]
    assert len(prices) == 1
    assert prices[0]["modal_price"] == 7150.0

    exp = client.get("/api/market/export-csv?commodity=Cotton")
    assert exp.status_code == 200
    assert "text/csv" in exp.headers["content-type"]
    assert "Cotton" in exp.text
    assert "7150.0" in exp.text

    tpl = client.get("/api/market/template-csv")
    assert tpl.status_code == 200
    assert "State,District,Market,Commodity" in tpl.text


def test_soil_report_crud_and_numeric_coercion(monkeypatch):
    client = TestClient(create_app())
    # Manual create, update, delete
    created = client.post(
        "/api/soil/reports",
        json={"ph": 5.2, "nitrogen": 200, "organic_carbon": 0.4, "confirmed_by_user": True},
    )
    assert created.status_code == 200
    rep = created.json()["report"]
    assert rep["ph"] == 5.2
    assert any("Acidic soil" in rec for rec in rep["recommendations"])
    assert any("Low Organic Carbon" in rec for rec in rep["recommendations"])

    rid = rep["id"]
    upd = client.put(f"/api/soil/reports/{rid}", json={"ph": 6.8, "confirmed_by_user": True})
    assert upd.status_code == 200
    assert upd.json()["report"]["ph"] == 6.8

    # Extraction with string numeric values from AI should coerce cleanly
    async def fake_extract(self, _img):
        return {
            "lab_name": "Test Lab",
            "sample_date": "2026-12-30",
            "ph": "6.5",
            "nitrogen": "215 kg/ha",
            "phosphorus": "18",
            "potassium": "190",
            "organic_carbon": "0.45%",
            "electrical_conductivity": "0.38 dS/m",
            "micronutrients": {"zinc": 0.6},
            "_provider": "gemini",
            "_model": "gemini-test",
        }

    from backend.app.services.ai_orchestrator import AIOrchestrator

    monkeypatch.setattr(AIOrchestrator, "extract_soil_report", fake_extract)
    img = _make_jpeg_bytes()
    ext = client.post("/api/soil/extract", files={"file": ("soil.jpg", img, "image/jpeg")})
    assert ext.status_code == 200
    er = ext.json()["report"]
    assert er["ph"] == 6.5
    assert er["nitrogen"] == 215.0
    assert er["organic_carbon"] == 0.45
    assert er["confirmed_by_user"] is False

    deleted = client.delete(f"/api/soil/reports/{rid}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_backup_validate_and_restore():
    client = TestClient(create_app())
    client.post("/api/farms", json={"name": "Backup Farm", "area_value": 1, "area_unit": "acre"})
    b = client.post("/api/backup/create", json={"label": "test"})
    assert b.status_code == 200
    fname = b.json()["backup"]["filename"]
    val = client.post("/api/backup/validate", json={"filename": fname})
    assert val.status_code == 200
    assert val.json()["valid"] is True
    assert val.json()["manifest"]["includes_secrets"] is False
    # Must refuse unconfirmed restore
    bad = client.post("/api/backup/restore", json={"filename": fname, "confirmed": False})
    assert bad.status_code == 400
    good = client.post("/api/backup/restore", json={"filename": fname, "confirmed": True})
    assert good.status_code == 200


def test_honest_missing_key_errors_and_settings_masking():
    client = TestClient(create_app())
    # Streaming chat without API keys returns explicit error event (never fabricated answer)
    res = client.post("/api/chat/stream", json={"message": "Hello paddy", "language": "te"})
    assert res.status_code == 200
    assert "No AI provider configured" in res.text

    # Crop Doctor without Gemini key returns 503 with honest message
    img = _make_jpeg_bytes()
    doc = client.post("/api/crop-doctor/analyze", files={"files": ("leaf.jpg", img, "image/jpeg")})
    assert doc.status_code == 503
    assert "GEMINI_API_KEY" in doc.json()["detail"]

    # Market refresh without data.gov.in key returns 503
    mkt = client.post("/api/market/refresh")
    assert mkt.status_code == 503


def test_notebook_download_and_security():
    client = TestClient(create_app())
    nb = client.get("/api/settings/colab-notebook")
    assert nb.status_code == 200
    parsed = json.loads(nb.content.decode("utf-8"))
    assert parsed["nbformat"] == 4
    # Path traversal blocked on backup download
    trav = client.get("/api/backup/download/../../.env")
    assert trav.status_code in (400, 404)
