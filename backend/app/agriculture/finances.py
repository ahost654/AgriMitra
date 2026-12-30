"""Deterministic farm financial planner and scenario analysis (pure Python arithmetic)."""

from __future__ import annotations

from typing import Any


def calculate_financial_plan(
    *,
    crop_name: str,
    area_acres: float,
    seed_cost: float = 0.0,
    fertilizer_cost: float = 0.0,
    pesticide_ipm_cost: float = 0.0,
    labour_cost: float = 0.0,
    irrigation_cost: float = 0.0,
    equipment_cost: float = 0.0,
    transport_cost: float = 0.0,
    other_cost: float = 0.0,
    expected_yield_quintals_per_acre: float = 0.0,
    expected_price_per_quintal: float = 0.0,
    available_budget_inr: float | None = None,
) -> dict[str, Any]:
    area = max(0.01, float(area_acres))
    costs = {
        "seed": float(seed_cost),
        "fertilizer": float(fertilizer_cost),
        "pesticide_ipm": float(pesticide_ipm_cost),
        "labour": float(labour_cost),
        "irrigation": float(irrigation_cost),
        "equipment": float(equipment_cost),
        "transport": float(transport_cost),
        "other": float(other_cost),
    }
    total_cost = round(sum(costs.values()), 2)
    cost_per_acre = round(total_cost / area, 2)

    total_yield_q = round(float(expected_yield_quintals_per_acre) * area, 2)
    price_q = float(expected_price_per_quintal)
    expected_revenue = round(total_yield_q * price_q, 2)
    net_profit = round(expected_revenue - total_cost, 2)
    roi_percent = round((net_profit / total_cost) * 100.0, 2) if total_cost > 0 else 0.0

    breakeven_yield_q = round(total_cost / price_q, 2) if price_q > 0 else None
    breakeven_yield_per_acre = round(breakeven_yield_q / area, 2) if breakeven_yield_q is not None else None
    breakeven_price_per_q = round(total_cost / total_yield_q, 2) if total_yield_q > 0 else None

    capital_gap = None
    if available_budget_inr is not None:
        capital_gap = round(float(available_budget_inr) - total_cost, 2)

    def _scenario(label: str, yield_mult: float, price_mult: float) -> dict[str, Any]:
        y = round(total_yield_q * yield_mult, 2)
        p = round(price_q * price_mult, 2)
        rev = round(y * p, 2)
        prof = round(rev - total_cost, 2)
        roi = round((prof / total_cost) * 100.0, 2) if total_cost > 0 else 0.0
        return {
            "scenario": label,
            "yield_quintals": y,
            "price_per_quintal": p,
            "revenue_inr": rev,
            "profit_inr": prof,
            "roi_percent": roi,
        }

    scenarios = [
        _scenario("Conservative (-20% yield, -10% price)", 0.80, 0.90),
        _scenario("Moderate (expected baseline)", 1.00, 1.00),
        _scenario("Optimistic (+15% yield, +10% price)", 1.15, 1.10),
    ]

    return {
        "crop_name": crop_name,
        "area_acres": area,
        "cost_breakdown_inr": costs,
        "total_cost_inr": total_cost,
        "cost_per_acre_inr": cost_per_acre,
        "total_expected_yield_quintals": total_yield_q,
        "expected_price_per_quintal_inr": price_q,
        "expected_revenue_inr": expected_revenue,
        "net_profit_inr": net_profit,
        "roi_percent": roi_percent,
        "breakeven_yield_quintals": breakeven_yield_q,
        "breakeven_yield_per_acre": breakeven_yield_per_acre,
        "breakeven_price_per_quintal_inr": breakeven_price_per_q,
        "available_budget_inr": available_budget_inr,
        "capital_surplus_or_deficit_inr": capital_gap,
        "scenarios": scenarios,
        "disclaimer": (
            "Financial projections are deterministic calculations based strictly on your entered figures. "
            "Agricultural profits depend on weather, yield, pests, and market prices and cannot be guaranteed."
        ),
    }
