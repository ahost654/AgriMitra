"""Local user profile, optional password hashing, data export, and deletion endpoints."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException

from ..database import get_connection, transaction, utc_now_iso
from ..schemas import ProfileUpdateRequest
from ..security import hash_password, verify_password

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("")
def get_profile() -> dict[str, Any]:
    row = get_connection().execute(
        "SELECT id, name, language, region, state, district, is_guest, password_hash, created_at, updated_at FROM user_profiles WHERE id = 'default'"
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Profile not found.")
    d = dict(row)
    d["has_password"] = bool(d.pop("password_hash", ""))
    d["is_guest"] = bool(d["is_guest"])
    return {"profile": d}


@router.put("")
def update_profile(req: ProfileUpdateRequest) -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM user_profiles WHERE id = 'default'").fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Profile not found.")
    pw_hash = row["password_hash"]
    if req.new_password:
        if pw_hash and req.current_password and not verify_password(req.current_password, pw_hash):
            raise HTTPException(status_code=403, detail="Current password is incorrect.")
        pw_hash = hash_password(req.new_password)

    with transaction() as tconn:
        tconn.execute(
            """
            UPDATE user_profiles SET
                name = ?, language = ?, region = ?, state = ?, district = ?,
                password_hash = ?, is_guest = ?, updated_at = ?
            WHERE id = 'default'
            """,
            (
                req.name if req.name is not None else row["name"],
                req.language if req.language is not None else row["language"],
                req.region if req.region is not None else row["region"],
                req.state if req.state is not None else row["state"],
                req.district if req.district is not None else row["district"],
                pw_hash,
                0 if req.name else row["is_guest"],
                utc_now_iso(),
            ),
        )
    return get_profile()


@router.get("/export")
def export_user_data() -> dict[str, Any]:
    """Export all local non-secret user data as JSON."""
    conn = get_connection()
    tables = (
        "farms",
        "fields",
        "crop_cycles",
        "conversations",
        "messages",
        "user_memory",
        "diagnosis_reports",
        "financial_plans",
        "expenses",
        "soil_reports",
        "farm_activities",
        "reminders",
    )
    bundle: dict[str, Any] = {"exported_at": utc_now_iso(), "includes_secrets": False}
    for tbl in tables:
        bundle[tbl] = [dict(r) for r in conn.execute(f"SELECT * FROM {tbl}").fetchall()]
    return bundle


@router.delete("/data")
def delete_all_user_data(confirm: bool = False) -> dict[str, Any]:
    if not confirm:
        raise HTTPException(status_code=400, detail="Set confirm=true to delete local user data.")
    with transaction() as conn:
        for tbl in (
            "messages",
            "conversation_summaries",
            "conversations",
            "diagnosis_reports",
            "crop_recommendations",
            "irrigation_plans",
            "expenses",
            "financial_plans",
            "soil_reports",
            "farm_activities",
            "reminders",
            "user_memory",
            "crop_cycles",
            "fields",
            "farms",
            "ai_usage_stats",
        ):
            conn.execute(f"DELETE FROM {tbl}")
    return {"deleted": True}
