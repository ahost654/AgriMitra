"""Deterministic rule-based crop recommendation engine.

Applies hard-constraint rejection first (season, water scarcity, duration, budget ceiling),
then ranks eligible crops using transparent scoring factors.
"""

from __future__ import annotations

from typing import Any

from .crops_data import CROPS_CATALOG, find_crop_by_name

WATER_RANK = {"low": 1, "medium": 2, "high": 3}
LABOUR_RANK = {"low": 1, "medium": 2, "high": 3}
RISK_RANK = {"low": 1, "medium": 2, "high": 3}


def recommend_crops(
    *,
    season: str = "Kharif",
    soil_type: str = "loamy",
    soil_ph: float | None = 6.8,
    area_acres: float = 2.0,
    water_availability: str = "medium",
    irrigation_method: str = "drip",
    expected_rainfall_mm: float | None = None,
    budget_inr: float | None = None,
    labour_availability: str = "medium",
    previous_crop: str = "",
    max_duration_days: int | None = None,
    risk_tolerance: str = "medium",
    state: str = "Telangana",
) -> dict[str, Any]:
    soil_norm = soil_type.strip().lower()
    water_level = WATER_RANK.get(water_availability.lower(), 2)
    labour_level = LABOUR_RANK.get(labour_availability.lower(), 2)
    risk_level = RISK_RANK.get(risk_tolerance.lower(), 2)
    prev_crop_obj = find_crop_by_name(previous_crop) if previous_crop else None
    prev_group = prev_crop_obj["rotation_group"] if prev_crop_obj else ""

    recommended: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for crop in CROPS_CATALOG:
        reasons_reject: list[str] = []
        reasons_fit: list[str] = []
        score = 50.0

        # Hard constraint 1: Season
        if season not in crop["seasons"]:
            reasons_reject.append(f"Not typically suited for {season} season (best: {', '.join(crop['seasons'])}).")

        # Hard constraint 2: Severe water mismatch
        crop_water = WATER_RANK[crop["water_need"]]
        if water_level == 1 and crop_water == 3:
            reasons_reject.append("Requires high water availability; unsuitable for low-water conditions.")
        elif expected_rainfall_mm is not None and expected_rainfall_mm < 350 and crop_water == 3 and irrigation_method.lower() == "rainfed":
            reasons_reject.append("Expected rainfall is too low for a high-water crop under rainfed conditions.")

        # Hard constraint 3: Maximum duration
        if max_duration_days and crop["duration_days"][0] > max_duration_days:
            reasons_reject.append(
                f"Minimum duration ({crop['duration_days'][0]} days) exceeds your limit ({max_duration_days} days)."
            )

        # Hard constraint 4: Hard budget ceiling (cannot afford even conservative min cost)
        min_total_cost = crop["cost_per_acre_inr"][0] * area_acres
        max_total_cost = crop["cost_per_acre_inr"][1] * area_acres
        mid_total_cost = (min_total_cost + max_total_cost) / 2.0
        if budget_inr is not None and budget_inr > 0 and min_total_cost > budget_inr * 1.1:
            reasons_reject.append(
                f"Estimated minimum investment (₹{min_total_cost:,.0f}) exceeds available budget (₹{budget_inr:,.0f})."
            )

        if reasons_reject:
            rejected.append({"crop": crop["name"], "reasons": reasons_reject})
            continue

        # Soft scoring: Soil match
        if any(s in soil_norm or soil_norm in s for s in crop["soil_types"]):
            score += 18
            reasons_fit.append(f"Well-suited for {soil_type} soil.")
        else:
            score -= 6

        # Soft scoring: Soil pH
        if soil_ph is not None:
            if crop["ph_min"] <= soil_ph <= crop["ph_max"]:
                score += 10
                reasons_fit.append(f"Soil pH {soil_ph:.1f} is within optimal range ({crop['ph_min']}–{crop['ph_max']}).")
            else:
                score -= 10
                reasons_fit.append(f"Soil pH {soil_ph:.1f} is slightly outside optimal {crop['ph_min']}–{crop['ph_max']}.")

        # Soft scoring: Water efficiency match
        if crop_water <= water_level:
            score += 10
            reasons_fit.append(f"Water requirement ({crop['water_need']}) matches farm availability ({water_availability}).")
        else:
            score -= 8

        # Soft scoring: Labour match
        crop_labour = LABOUR_RANK[crop["labour_need"]]
        if crop_labour <= labour_level:
            score += 6
        else:
            score -= 6

        # Soft scoring: Risk tolerance
        crop_risk = RISK_RANK[crop["risk_level"]]
        if crop_risk <= risk_level:
            score += 6
        else:
            score -= 10

        # Soft scoring: Crop rotation benefit
        if prev_group:
            if prev_group == crop["rotation_group"]:
                score -= 10
                reasons_fit.append("Same crop family as previous crop; consider rotating to reduce pest/disease buildup.")
            elif crop["rotation_group"] == "legume":
                score += 12
                reasons_fit.append("Legume rotation bonus: helps naturally replenish soil nitrogen.")
            else:
                score += 6
                reasons_fit.append("Good crop rotation choice after previous crop.")

        # Deterministic financial scenarios for requested area
        y_low, y_high = crop["yield_quintals_per_acre"]
        p_low, p_high = crop["indicative_price_inr_per_q"]
        y_mid = (y_low + y_high) / 2.0
        p_mid = (p_low + p_high) / 2.0

        cons_rev = round(y_low * area_acres * p_low, 2)
        mod_rev = round(y_mid * area_acres * p_mid, 2)
        opt_rev = round(y_high * area_acres * p_high, 2)

        recommended.append(
            {
                "id": crop["id"],
                "name": crop["name"],
                "local_names": crop["local_names"],
                "score": round(max(0.0, min(100.0, score)), 1),
                "water_requirement": crop["water_need"],
                "duration_days": f"{crop['duration_days'][0]}–{crop['duration_days'][1]} days",
                "sowing_window": crop["sowing_window"].get(season, ""),
                "estimated_investment_inr": [round(min_total_cost, 0), round(max_total_cost, 0)],
                "expected_yield_quintals": [round(y_low * area_acres, 1), round(y_high * area_acres, 1)],
                "revenue_scenarios_inr": {
                    "conservative": cons_rev,
                    "moderate": mod_rev,
                    "optimistic": opt_rev,
                },
                "profit_scenarios_inr": {
                    "conservative": round(cons_rev - max_total_cost, 2),
                    "moderate": round(mod_rev - mid_total_cost, 2),
                    "optimistic": round(opt_rev - min_total_cost, 2),
                },
                "risk_level": crop["risk_level"],
                "major_risks": crop["risks"],
                "reasons": reasons_fit,
                "sources": [crop["kc_source"], crop["advisory_source"]],
            }
        )

    recommended.sort(key=lambda x: x["score"], reverse=True)
    return {
        "inputs": {
            "state": state,
            "season": season,
            "soil_type": soil_type,
            "soil_ph": soil_ph,
            "area_acres": area_acres,
            "water_availability": water_availability,
            "irrigation_method": irrigation_method,
            "budget_inr": budget_inr,
            "previous_crop": previous_crop,
        },
        "recommended": recommended,
        "rejected": rejected,
        "disclaimer": (
            "Indicative planning estimates only based on curated ICAR/PJTAU/FAO-56 reference ranges. "
            "Always verify seed variety, sowing window, and mandi rates with your local KVK or agriculture officer."
        ),
    }
