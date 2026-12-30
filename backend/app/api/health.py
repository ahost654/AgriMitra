"""Health check, runtime memory/storage metrics, and dashboard summary endpoints."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from .. import __version__
from ..config import get_settings
from ..database import get_connection, get_db_size_bytes

router = APIRouter(prefix="/api", tags=["health"])
_START_TIME = time.time()


def get_process_memory_mb() -> float:
    """Measure current Python backend RSS memory without external dependencies."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            kernel32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            handle = kernel32.GetCurrentProcess()
            if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return round(counters.WorkingSetSize / (1024 * 1024), 2)
        except Exception:
            pass
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux reports KB, macOS reports bytes
        divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
        return round(usage / divisor, 2)
    except Exception:
        return 0.0


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file() and f.name != ".gitkeep")


@router.get("/health")
def health_check() -> dict[str, Any]:
    s = get_settings()
    return {
        "status": "ok",
        "app": s.app_name,
        "version": __version__,
        "uptime_seconds": int(time.time() - _START_TIME),
        "backend_rss_mb": get_process_memory_mb(),
    }


@router.get("/metrics")
def runtime_metrics() -> dict[str, Any]:
    s = get_settings()
    conn = get_connection()
    return {
        "version": __version__,
        "python_version": sys.version.split()[0],
        "pid": os.getpid(),
        "uptime_seconds": int(time.time() - _START_TIME),
        "backend_rss_mb": get_process_memory_mb(),
        "memory_target_mb": 700,
        "db_size_bytes": get_db_size_bytes(s.database_path),
        "uploads_size_bytes": _dir_size_bytes(s.upload_directory),
        "backups_size_bytes": _dir_size_bytes(s.backup_directory),
        "counts": {
            "farms": conn.execute("SELECT COUNT(*) FROM farms").fetchone()[0],
            "conversations": conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0],
            "diagnoses": conn.execute("SELECT COUNT(*) FROM diagnosis_reports").fetchone()[0],
            "knowledge_docs": conn.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0],
            "reminders_pending": conn.execute("SELECT COUNT(*) FROM reminders WHERE is_completed = 0").fetchone()[0],
        },
        "providers": {
            "groq_configured": bool(s.groq_api_key.strip()),
            "gemini_configured": bool(s.gemini_api_key.strip()),
            "data_gov_configured": bool(s.data_gov_in_api_key.strip()),
            "bhashini_configured": bool(s.bhashini_enabled and s.bhashini_api_key.strip()),
            "open_meteo": True,
        },
    }


@router.get("/dashboard")
def dashboard_summary() -> dict[str, Any]:
    conn = get_connection()
    s = get_settings()
    farms = [dict(r) for r in conn.execute("SELECT id, name, district, state, area_value, area_unit, latitude, longitude FROM farms ORDER BY updated_at DESC LIMIT 5").fetchall()]
    recent_reports = [dict(r) for r in conn.execute("SELECT id, identified_crop, visible_severity, qualitative_confidence, source_mode, model, created_at FROM diagnosis_reports ORDER BY created_at DESC LIMIT 4").fetchall()]
    upcoming_reminders = [dict(r) for r in conn.execute("SELECT id, title, category, due_date, due_time FROM reminders WHERE is_completed = 0 ORDER BY due_date ASC LIMIT 5").fetchall()]
    recent_chats = [dict(r) for r in conn.execute("SELECT id, title, mode, language, updated_at FROM conversations ORDER BY updated_at DESC LIMIT 4").fetchall()]
    return {
        "default_language": s.default_language,
        "providers_ready": {
            "groq": bool(s.groq_api_key.strip()),
            "gemini": bool(s.gemini_api_key.strip()),
            "data_gov": bool(s.data_gov_in_api_key.strip()),
            "bhashini": bool(s.bhashini_enabled and s.bhashini_api_key.strip()),
        },
        "farms": farms,
        "recent_reports": recent_reports,
        "upcoming_reminders": upcoming_reminders,
        "recent_chats": recent_chats,
    }
