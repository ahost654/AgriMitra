"""Consistent local backup and restore service using SQLite backup API.

IMPORTANT: Never includes unencrypted `.env` API secrets inside ordinary backup archives.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import Settings
from ..database import close_all_connections, get_connection
from ..security import safe_resolve_child


def create_backup(settings: Settings, label: str = "") -> dict[str, Any]:
    settings.ensure_directories()
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_label = "".join(c for c in label if c.isalnum() or c in ("-", "_"))[:24]
    suffix = f"_{safe_label}" if safe_label else ""
    archive_name = f"agrimitra_backup_{ts}{suffix}.zip"
    archive_path = settings.backup_directory / archive_name

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        db_snapshot = tmp / "agrimitra.db"

        if settings.database_path.exists():
            src_conn = get_connection(settings.database_path)
            dst_conn = sqlite3.connect(str(db_snapshot))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()

        manifest = {
            "app": settings.app_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "includes_secrets": False,
            "database_included": db_snapshot.exists(),
        }

        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))
            if db_snapshot.exists():
                zf.write(db_snapshot, arcname="agrimitra.db")
            if settings.upload_directory.exists():
                for f in settings.upload_directory.rglob("*"):
                    if f.is_file() and f.name != ".gitkeep":
                        rel = f.relative_to(settings.upload_directory)
                        zf.write(f, arcname=f"uploads/{rel.as_posix()}")
            if settings.knowledge_directory.exists():
                for f in settings.knowledge_directory.rglob("*"):
                    if f.is_file() and f.name != ".gitkeep":
                        rel = f.relative_to(settings.knowledge_directory)
                        zf.write(f, arcname=f"knowledge/{rel.as_posix()}")

    return {
        "filename": archive_name,
        "path": str(archive_path),
        "size_bytes": archive_path.stat().st_size,
        "created_at": manifest["created_at"],
        "includes_secrets": False,
    }


def list_backups(settings: Settings) -> list[dict[str, Any]]:
    settings.ensure_directories()
    items = []
    for p in sorted(settings.backup_directory.glob("agrimitra_backup_*.zip"), reverse=True):
        items.append({
            "filename": p.name,
            "size_bytes": p.stat().st_size,
            "modified_at": datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat(),
        })
    return items


def validate_backup_archive(archive_path: Path) -> dict[str, Any]:
    if not archive_path.exists():
        raise FileNotFoundError(f"Backup archive not found: {archive_path.name}")
    with zipfile.ZipFile(archive_path, "r") as zf:
        names = zf.namelist()
        if "manifest.json" not in names or "agrimitra.db" not in names:
            raise ValueError("Invalid backup archive: missing manifest.json or agrimitra.db.")
        # Prevent zip-slip paths
        for name in names:
            if name.startswith("/") or ".." in Path(name).parts or ":" in name:
                raise ValueError(f"Unsafe path detected inside backup archive: {name}")
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        # Verify DB integrity in temp file
        with tempfile.TemporaryDirectory() as tmpdir:
            db_test = Path(tmpdir) / "agrimitra.db"
            db_test.write_bytes(zf.read("agrimitra.db"))
            conn = sqlite3.connect(str(db_test))
            try:
                chk = conn.execute("PRAGMA integrity_check;").fetchone()[0]
                if chk != "ok":
                    raise ValueError(f"Backup SQLite integrity check failed: {chk}")
            finally:
                conn.close()
    return {"valid": True, "manifest": manifest, "entry_count": len(names)}


def restore_backup(archive_filename: str, settings: Settings, *, confirmed: bool = False) -> dict[str, Any]:
    if not confirmed:
        raise ValueError("Explicit confirmation is required before replacing existing data.")
    archive_path = safe_resolve_child(settings.backup_directory, archive_filename)
    validation = validate_backup_archive(archive_path)

    # Create a safety snapshot before overwriting
    safety = create_backup(settings, label="pre_restore")
    close_all_connections()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(tmp)

        src_db = tmp / "agrimitra.db"
        if src_db.exists():
            # Use SQLite backup API when DB exists to safely overwrite WAL state on Windows
            if settings.database_path.exists():
                src_conn = sqlite3.connect(str(src_db))
                dst_conn = sqlite3.connect(str(settings.database_path))
                try:
                    src_conn.backup(dst_conn)
                    dst_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                finally:
                    src_conn.close()
                    dst_conn.close()
            else:
                shutil.copy2(src_db, settings.database_path)

        src_uploads = tmp / "uploads"
        if src_uploads.exists():
            settings.upload_directory.mkdir(parents=True, exist_ok=True)
            for f in src_uploads.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(src_uploads)
                    dest = settings.upload_directory / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)

        src_knowledge = tmp / "knowledge"
        if src_knowledge.exists():
            settings.knowledge_directory.mkdir(parents=True, exist_ok=True)
            for f in src_knowledge.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(src_knowledge)
                    dest = settings.knowledge_directory / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)

    return {
        "restored_from": archive_filename,
        "safety_backup": safety["filename"],
        "validation": validation,
    }
