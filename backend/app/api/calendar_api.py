"""Farm calendar & reminders API (no separate background worker)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException

from ..database import get_connection, transaction, utc_now_iso
from ..schemas import ReminderCreateRequest

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


@router.get("/reminders")
def list_reminders() -> dict[str, Any]:
    rows = get_connection().execute(
        "SELECT * FROM reminders ORDER BY is_completed ASC, due_date ASC, due_time ASC LIMIT 200"
    ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["is_completed"] = bool(d["is_completed"])
        items.append(d)
    return {
        "reminders": items,
        "notice": "Reminders are stored locally and shown via in-app/browser notifications. They will not fire when both this local app and browser are closed.",
    }


@router.post("/reminders")
def create_reminder(req: ReminderCreateRequest) -> dict[str, Any]:
    rid = str(uuid.uuid4())
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO reminders (id, farm_id, title, category, due_date, due_time, notes, is_completed, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (rid, req.farm_id, req.title, req.category, req.due_date, req.due_time, req.notes, utc_now_iso()),
        )
    d = dict(get_connection().execute("SELECT * FROM reminders WHERE id = ?", (rid,)).fetchone())
    d["is_completed"] = bool(d["is_completed"])
    return {"reminder": d}


@router.post("/reminders/{reminder_id}/toggle")
def toggle_reminder(reminder_id: str) -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute("SELECT is_completed FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    new_val = 0 if row["is_completed"] else 1
    with transaction() as tconn:
        tconn.execute("UPDATE reminders SET is_completed = ? WHERE id = ?", (new_val, reminder_id))
    return {"id": reminder_id, "is_completed": bool(new_val)}


@router.delete("/reminders/{reminder_id}")
def delete_reminder(reminder_id: str) -> dict[str, Any]:
    with transaction() as conn:
        cur = conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    return {"deleted": True}
