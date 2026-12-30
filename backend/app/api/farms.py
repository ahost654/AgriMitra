"""Farm management API: farms, fields, crop cycles, activities, and expenses."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..database import get_connection, transaction, utc_now_iso
from ..schemas import CropCycleCreateRequest, FarmActivityCreateRequest, FarmCreateRequest, FieldCreateRequest

router = APIRouter(prefix="/api/farms", tags=["farms"])


@router.get("")
def list_farms() -> dict[str, Any]:
    conn = get_connection()
    farms = [dict(r) for r in conn.execute("SELECT * FROM farms ORDER BY updated_at DESC").fetchall()]
    for f in farms:
        f["fields"] = [dict(r) for r in conn.execute("SELECT * FROM fields WHERE farm_id = ? ORDER BY name", (f["id"],)).fetchall()]
        f["crop_cycles"] = [dict(r) for r in conn.execute("SELECT * FROM crop_cycles WHERE farm_id = ? ORDER BY created_at DESC", (f["id"],)).fetchall()]
    return {"farms": farms}


@router.post("")
def create_farm(req: FarmCreateRequest) -> dict[str, Any]:
    farm_id = str(uuid.uuid4())
    now = utc_now_iso()
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO farms (
                id, profile_id, name, location, state, district, latitude, longitude,
                area_value, area_unit, soil_type, soil_ph, nitrogen, phosphorus, potassium,
                water_source, irrigation_method, water_availability, budget_inr,
                labour_availability, equipment_notes, notes, created_at, updated_at
            ) VALUES (?, 'default', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                farm_id, req.name, req.location, req.state, req.district, req.latitude, req.longitude,
                req.area_value, req.area_unit, req.soil_type, req.soil_ph, req.nitrogen, req.phosphorus, req.potassium,
                req.water_source, req.irrigation_method, req.water_availability, req.budget_inr,
                req.labour_availability, req.equipment_notes, req.notes, now, now,
            ),
        )
    row = get_connection().execute("SELECT * FROM farms WHERE id = ?", (farm_id,)).fetchone()
    return {"farm": dict(row)}


@router.delete("/{farm_id}")
def delete_farm(farm_id: str) -> dict[str, Any]:
    with transaction() as conn:
        cur = conn.execute("DELETE FROM farms WHERE id = ?", (farm_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return {"deleted": True}


@router.post("/fields")
def create_field(req: FieldCreateRequest) -> dict[str, Any]:
    fid = str(uuid.uuid4())
    now = utc_now_iso()
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO fields (id, farm_id, name, area_value, area_unit, soil_type, soil_ph, current_crop, previous_crop, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (fid, req.farm_id, req.name, req.area_value, req.area_unit, req.soil_type, req.soil_ph, req.current_crop, req.previous_crop, req.notes, now, now),
        )
    return {"field": dict(get_connection().execute("SELECT * FROM fields WHERE id = ?", (fid,)).fetchone())}


@router.post("/crop-cycles")
def create_crop_cycle(req: CropCycleCreateRequest) -> dict[str, Any]:
    cid = str(uuid.uuid4())
    now = utc_now_iso()
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO crop_cycles (id, farm_id, field_id, crop_name, season, sowing_date, expected_harvest_date, status, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
            """,
            (cid, req.farm_id, req.field_id, req.crop_name, req.season, req.sowing_date, req.expected_harvest_date, req.notes, now, now),
        )
    return {"crop_cycle": dict(get_connection().execute("SELECT * FROM crop_cycles WHERE id = ?", (cid,)).fetchone())}


@router.get("/activities")
def list_activities() -> dict[str, Any]:
    rows = get_connection().execute("SELECT * FROM farm_activities ORDER BY activity_date DESC LIMIT 100").fetchall()
    return {"activities": [dict(r) for r in rows]}


@router.post("/activities")
def create_activity(req: FarmActivityCreateRequest) -> dict[str, Any]:
    aid = str(uuid.uuid4())
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO farm_activities (id, farm_id, field_id, activity_type, title, notes, activity_date, cost_inr, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (aid, req.farm_id, req.field_id, req.activity_type, req.title, req.notes, req.activity_date, req.cost_inr, utc_now_iso()),
        )
    return {"activity": dict(get_connection().execute("SELECT * FROM farm_activities WHERE id = ?", (aid,)).fetchone())}


class ExpenseCreateRequest(BaseModel):
    farm_id: str | None = None
    category: str
    description: str = ""
    amount_inr: float
    expense_date: str


@router.get("/expenses")
def list_expenses() -> dict[str, Any]:
    rows = get_connection().execute("SELECT * FROM expenses ORDER BY expense_date DESC LIMIT 100").fetchall()
    total = sum(float(r["amount_inr"]) for r in rows)
    return {"expenses": [dict(r) for r in rows], "total_inr": round(total, 2)}


@router.post("/expenses")
def add_expense(req: ExpenseCreateRequest) -> dict[str, Any]:
    eid = str(uuid.uuid4())
    with transaction() as conn:
        conn.execute(
            "INSERT INTO expenses (id, farm_id, category, description, amount_inr, expense_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (eid, req.farm_id, req.category, req.description, req.amount_inr, req.expense_date, utc_now_iso()),
        )
    return {"expense": dict(get_connection().execute("SELECT * FROM expenses WHERE id = ?", (eid,)).fetchone())}


@router.delete("/expenses/{expense_id}")
def delete_expense(expense_id: str) -> dict[str, Any]:
    with transaction() as conn:
        cur = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Expense not found.")
    return {"deleted": True}
