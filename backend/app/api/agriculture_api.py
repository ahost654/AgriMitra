"""Deterministic agriculture engines API: crops, recommendations, irrigation, finances, units, schemes."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from ..agriculture.crop_recommender import recommend_crops
from ..agriculture.crops_data import CROPS_CATALOG
from ..agriculture.finances import calculate_financial_plan
from ..agriculture.irrigation import calculate_irrigation_plan
from ..agriculture.schemes_data import GOVERNMENT_SCHEMES
from ..agriculture.units import convert_area, convert_mass, convert_volume, format_inr
from ..config import get_settings
from ..database import get_connection, transaction, utc_now_iso
from ..providers import ProviderError
from ..schemas import CropRecommendRequest, FinancialPlanRequest, IrrigationPlanRequest
from ..services.ai_orchestrator import AIOrchestrator

router = APIRouter(prefix="/api/agri", tags=["agriculture"])


@router.get("/crops")
def list_crops() -> dict[str, Any]:
    return {"crops": CROPS_CATALOG}


@router.post("/recommend-crops")
async def post_recommend_crops(req: CropRecommendRequest) -> dict[str, Any]:
    result = recommend_crops(
        season=req.season,
        soil_type=req.soil_type,
        soil_ph=req.soil_ph,
        area_acres=req.area_acres,
        water_availability=req.water_availability,
        irrigation_method=req.irrigation_method,
        expected_rainfall_mm=req.expected_rainfall_mm,
        budget_inr=req.budget_inr,
        labour_availability=req.labour_availability,
        previous_crop=req.previous_crop,
        max_duration_days=req.max_duration_days,
        risk_tolerance=req.risk_tolerance,
        state=req.state,
    )
    ai_explanation = ""
    ai_model = ""
    if req.explain_with_ai and result["recommended"]:
        top_names = ", ".join(c["name"] for c in result["recommended"][:3])
        orch = AIOrchestrator(get_settings())
        try:
            resp = await orch.chat_complete(
                [
                    {
                        "role": "system",
                        "content": f"Explain these deterministically ranked crop recommendations briefly for a farmer in language code '{req.language}'. Do not alter the numbers or invent yields.",
                    },
                    {
                        "role": "user",
                        "content": f"Top ranked crops: {top_names}. Inputs: {json.dumps(result['inputs'])}. Top details: {json.dumps(result['recommended'][:3])}",
                    },
                ],
                max_tokens=500,
                task="crop_recommend_explain",
            )
            ai_explanation = resp.text
            ai_model = f"{resp.provider}:{resp.model}"
        except ProviderError as exc:
            ai_explanation = f"AI explanation unavailable: {exc}"

    result["ai_explanation"] = ai_explanation
    result["ai_model"] = ai_model
    with transaction() as conn:
        conn.execute(
            "INSERT INTO crop_recommendations (id, farm_id, input_json, results_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), req.farm_id, json.dumps(req.model_dump()), json.dumps(result), utc_now_iso()),
        )
    return result


@router.post("/irrigation-plan")
def post_irrigation_plan(req: IrrigationPlanRequest) -> dict[str, Any]:
    result = calculate_irrigation_plan(
        crop_name=req.crop_name,
        growth_stage=req.growth_stage,
        area_acres=req.area_acres,
        soil_type=req.soil_type,
        irrigation_method=req.irrigation_method,
        et0_mm_per_day=req.et0_mm_per_day,
        expected_rainfall_mm_week=req.expected_rainfall_mm_week,
        water_available_liters_week=req.water_available_liters_week,
    )
    with transaction() as conn:
        conn.execute(
            "INSERT INTO irrigation_plans (id, farm_id, crop_name, growth_stage, input_json, result_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), req.farm_id, req.crop_name, req.growth_stage, json.dumps(req.model_dump()), json.dumps(result), utc_now_iso()),
        )
    return result


@router.post("/financial-plan")
def post_financial_plan(req: FinancialPlanRequest) -> dict[str, Any]:
    result = calculate_financial_plan(
        crop_name=req.crop_name,
        area_acres=req.area_acres,
        seed_cost=req.seed_cost,
        fertilizer_cost=req.fertilizer_cost,
        pesticide_ipm_cost=req.pesticide_ipm_cost,
        labour_cost=req.labour_cost,
        irrigation_cost=req.irrigation_cost,
        equipment_cost=req.equipment_cost,
        transport_cost=req.transport_cost,
        other_cost=req.other_cost,
        expected_yield_quintals_per_acre=req.expected_yield_quintals_per_acre,
        expected_price_per_quintal=req.expected_price_per_quintal,
        available_budget_inr=req.available_budget_inr,
    )
    result["formatted_total_cost"] = format_inr(result["total_cost_inr"])
    result["formatted_revenue"] = format_inr(result["expected_revenue_inr"])
    result["formatted_profit"] = format_inr(result["net_profit_inr"])
    if req.save:
        pid = str(uuid.uuid4())
        now = utc_now_iso()
        with transaction() as conn:
            conn.execute(
                "INSERT INTO financial_plans (id, farm_id, title, crop_name, area_acres, input_json, result_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (pid, req.farm_id, req.title, req.crop_name, req.area_acres, json.dumps(req.model_dump()), json.dumps(result), now, now),
            )
        result["saved_id"] = pid
    return result


@router.get("/financial-plans")
def list_financial_plans() -> dict[str, Any]:
    rows = get_connection().execute("SELECT * FROM financial_plans ORDER BY updated_at DESC LIMIT 30").fetchall()
    plans = []
    for r in rows:
        d = dict(r)
        d["input"] = json.loads(d.pop("input_json", "{}"))
        d["result"] = json.loads(d.pop("result_json", "{}"))
        plans.append(d)
    return {"plans": plans}


@router.get("/convert")
def convert_units(
    category: str = Query(..., pattern="^(area|mass|volume)$"),
    value: float = Query(...),
    from_unit: str = Query(...),
    to_unit: str = Query(...),
) -> dict[str, Any]:
    try:
        if category == "area":
            res = convert_area(value, from_unit, to_unit)
        elif category == "mass":
            res = convert_mass(value, from_unit, to_unit)
        else:
            res = convert_volume(value, from_unit, to_unit)
        return {"category": category, "input": value, "from_unit": from_unit, "to_unit": to_unit, "result": res}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/schemes")
def list_schemes(category: str = Query(default="")) -> dict[str, Any]:
    if category.strip():
        filtered = [s for s in GOVERNMENT_SCHEMES if category.lower() in s["category"].lower()]
        return {"schemes": filtered}
    return {"schemes": GOVERNMENT_SCHEMES}
