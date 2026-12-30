"""Lightweight deterministic FAO-56 irrigation planner (ETc = Kc × ET0)."""

from __future__ import annotations

from typing import Any

from .crops_data import find_crop_by_name
from .units import AREA_TO_SQM

IRRIGATION_EFFICIENCY = {
    "drip": 0.90,
    "subsurface_drip": 0.92,
    "sprinkler": 0.75,
    "furrow": 0.60,
    "border": 0.60,
    "flood": 0.50,
    "basin": 0.55,
    "rainfed": 1.00,
}

# Effective rainfall factor (conservative estimate for farm runoff/evaporation losses)
EFFECTIVE_RAIN_FACTOR = 0.75

SOIL_RETENTION_NOTES = {
    "sandy": "Low water-holding capacity: prefer smaller, more frequent irrigation doses.",
    "sandy loam": "Moderate-low water holding: split weekly requirement into 2–4 events.",
    "loamy": "Balanced water-holding capacity and aeration.",
    "red": "Moderate retention; mulching helps reduce evaporation.",
    "clay loam": "Good retention: avoid over-irrigation to prevent root aeration stress.",
    "black cotton": "High water-holding capacity: watch for cracking when dry and waterlogging when wet.",
    "clay": "High retention, slow infiltration: longer intervals between irrigations.",
}


def calculate_irrigation_plan(
    *,
    crop_name: str,
    growth_stage: str = "mid",
    area_acres: float = 1.0,
    soil_type: str = "loamy",
    irrigation_method: str = "drip",
    et0_mm_per_day: float = 5.0,
    expected_rainfall_mm_week: float = 0.0,
    water_available_liters_week: float | None = None,
) -> dict[str, Any]:
    crop = find_crop_by_name(crop_name)
    if crop:
        kc = float(crop["kc"].get(growth_stage, crop["kc"]["mid"]))
        kc_source = crop["kc_source"]
        resolved_crop = crop["name"]
    else:
        default_kc = {"initial": 0.45, "development": 0.75, "mid": 1.10, "late": 0.60}
        kc = default_kc.get(growth_stage, 1.0)
        kc_source = "Generic FAO-56 fallback estimate (crop not in curated table)"
        resolved_crop = crop_name

    # ETc = Kc * ET0 (mm/day). 1 mm over 1 sq.m = 1 liter.
    etc_mm_day = round(kc * et0_mm_per_day, 2)
    etc_mm_week = round(etc_mm_day * 7.0, 2)

    effective_rain_mm_week = round(max(0.0, expected_rainfall_mm_week) * EFFECTIVE_RAIN_FACTOR, 2)
    net_irrigation_mm_week = round(max(0.0, etc_mm_week - effective_rain_mm_week), 2)

    method_key = irrigation_method.strip().lower().replace(" ", "_")
    efficiency = IRRIGATION_EFFICIENCY.get(method_key, 0.70)
    gross_irrigation_mm_week = round(net_irrigation_mm_week / efficiency, 2) if efficiency > 0 else net_irrigation_mm_week

    area_sqm = area_acres * AREA_TO_SQM["acre"]
    net_liters_week = round(net_irrigation_mm_week * area_sqm, 0)
    gross_liters_week = round(gross_irrigation_mm_week * area_sqm, 0)
    gross_liters_day = round(gross_liters_week / 7.0, 0)

    shortage_warning = ""
    if water_available_liters_week is not None and water_available_liters_week < gross_liters_week:
        deficit = round(gross_liters_week - water_available_liters_week, 0)
        shortage_warning = (
            f"Water deficit alert: weekly demand (~{gross_liters_week:,.0f} L) exceeds available supply "
            f"({water_available_liters_week:,.0f} L) by ~{deficit:,.0f} L. "
            "Consider mulching, deficit irrigation during non-critical stages, or shifting to drip."
        )

    soil_note = SOIL_RETENTION_NOTES.get(
        soil_type.strip().lower(),
        "Adjust irrigation frequency to match observed soil texture and field drainage.",
    )

    if net_irrigation_mm_week <= 0.5:
        recommendation = "Expected rainfall covers most crop water demand this week. Hold irrigation and inspect field drainage."
    elif method_key in {"drip", "subsurface_drip"}:
        recommendation = (
            f"Apply approximately {gross_liters_day:,.0f} L/day (or split into alternate-day doses) via drip "
            f"for {area_acres:.2f} acre(s). Recheck after rain."
        )
    else:
        events = 2 if "clay" in soil_type.lower() or "black" in soil_type.lower() else 3
        per_event = round(gross_liters_week / events, 0)
        recommendation = (
            f"Split weekly gross requirement (~{gross_liters_week:,.0f} L) into {events} irrigation events "
            f"of ~{per_event:,.0f} L each, preferably early morning or evening."
        )

    return {
        "crop": resolved_crop,
        "growth_stage": growth_stage,
        "area_acres": area_acres,
        "et0_mm_per_day": et0_mm_per_day,
        "kc": kc,
        "kc_source": kc_source,
        "etc_mm_per_day": etc_mm_day,
        "etc_mm_per_week": etc_mm_week,
        "expected_rainfall_mm_week": expected_rainfall_mm_week,
        "effective_rainfall_mm_week": effective_rain_mm_week,
        "net_irrigation_mm_week": net_irrigation_mm_week,
        "irrigation_method": irrigation_method,
        "irrigation_efficiency": efficiency,
        "gross_irrigation_mm_week": gross_irrigation_mm_week,
        "net_liters_week": net_liters_week,
        "gross_liters_week": gross_liters_week,
        "gross_liters_day": gross_liters_day,
        "water_shortage_warning": shortage_warning,
        "soil_note": soil_note,
        "recommendation": recommendation,
        "methodology": "FAO-56 Penman-Monteith crop evapotranspiration: ETc = Kc × ET0 (1 mm = 1 L/m²).",
        "disclaimer": (
            "Indicative calculation only. Does not measure actual soil moisture. "
            "Always confirm field soil moisture before irrigating."
        ),
    }
