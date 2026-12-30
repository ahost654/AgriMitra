"""Tests for deterministic agricultural engines: units, crops, irrigation, finances."""

from __future__ import annotations

from backend.app.agriculture.crop_recommender import recommend_crops
from backend.app.agriculture.finances import calculate_financial_plan
from backend.app.agriculture.irrigation import calculate_irrigation_plan
from backend.app.agriculture.units import convert_area, convert_mass, convert_volume, format_inr


def test_unit_conversions():
    assert convert_area(1, "acre", "gunta") == 40.0
    assert convert_area(1, "hectare", "acre") == 2.4711
    assert convert_mass(1, "quintal", "kg") == 100.0
    assert convert_mass(2.5, "tonne", "quintal") == 25.0
    assert convert_volume(1, "kl", "litre") == 1000.0
    assert format_inr(125000) == "₹1,25,000.00"
    assert format_inr(-500.5) == "-₹500.50"


def test_crop_recommender_hard_constraints():
    res = recommend_crops(
        season="Kharif",
        soil_type="black cotton",
        water_availability="low",
        area_acres=2.0,
        budget_inr=30000,
        previous_crop="Cotton",
    )
    rec_names = [c["name"] for c in res["recommended"]]
    rej_names = [r["crop"] for r in res["rejected"]]
    # High-water rice must be rejected under low water
    assert "Rice (Paddy)" in rej_names
    assert "Rice (Paddy)" not in rec_names
    # Rabi-only wheat must be rejected in Kharif
    assert "Wheat" in rej_names
    # Legume rotation crops should be recommended
    assert any("Red Gram" in n or "Green Gram" in n for n in rec_names)


def test_irrigation_fao56_math():
    plan = calculate_irrigation_plan(
        crop_name="Cotton",
        growth_stage="mid",
        area_acres=1.0,
        irrigation_method="drip",
        et0_mm_per_day=5.0,
        expected_rainfall_mm_week=10.0,
        water_available_liters_week=10000.0,
    )
    assert plan["kc"] == 1.18
    assert plan["etc_mm_per_day"] == 5.9
    assert plan["effective_rainfall_mm_week"] == 7.5
    assert plan["net_irrigation_mm_week"] == 33.8  # 41.3 - 7.5
    assert plan["irrigation_efficiency"] == 0.9
    assert "Water deficit alert" in plan["water_shortage_warning"]


def test_financial_planner_deterministic():
    plan = calculate_financial_plan(
        crop_name="Maize",
        area_acres=2.0,
        seed_cost=4000,
        fertilizer_cost=6000,
        labour_cost=10000,
        expected_yield_quintals_per_acre=20,
        expected_price_per_quintal=2000,
        available_budget_inr=25000,
    )
    assert plan["total_cost_inr"] == 20000.0
    assert plan["cost_per_acre_inr"] == 10000.0
    assert plan["total_expected_yield_quintals"] == 40.0
    assert plan["expected_revenue_inr"] == 80000.0
    assert plan["net_profit_inr"] == 60000.0
    assert plan["roi_percent"] == 300.0
    assert plan["breakeven_yield_quintals"] == 10.0
    assert plan["breakeven_price_per_quintal_inr"] == 500.0
    assert plan["capital_surplus_or_deficit_inr"] == 5000.0
    assert len(plan["scenarios"]) == 3
