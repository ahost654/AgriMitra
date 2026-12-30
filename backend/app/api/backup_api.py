"""Local backup and restore API endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..config import get_settings
from ..security import safe_resolve_child
from ..services.backup_service import create_backup, list_backups, restore_backup, validate_backup_archive

router = APIRouter(prefix="/api/backup", tags=["backup"])


@router.get("")
def get_backups() -> dict[str, Any]:
    return {"backups": list_backups(get_settings())}


class CreateBackupRequest(BaseModel):
    label: str = ""


@router.post("/create")
def post_create_backup(req: CreateBackupRequest) -> dict[str, Any]:
    return {"backup": create_backup(get_settings(), label=req.label)}


@router.get("/download/{filename}")
def download_backup(filename: str) -> FileResponse:
    try:
        path = safe_resolve_child(get_settings().backup_directory, filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not path.exists():
        raise HTTPException(status_code=404, detail="Backup archive not found.")
    return FileResponse(path=str(path), filename=filename, media_type="application/zip")


class RestoreRequest(BaseModel):
    filename: str
    confirmed: bool = False


@router.post("/validate")
def validate_backup(req: RestoreRequest) -> dict[str, Any]:
    try:
        path = safe_resolve_child(get_settings().backup_directory, req.filename)
        return validate_backup_archive(path)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/restore")
def post_restore(req: RestoreRequest) -> dict[str, Any]:
    try:
        return restore_backup(req.filename, get_settings(), confirmed=req.confirmed)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
