"""SQLite database management with WAL mode, foreign keys, FTS5, and versioned migrations."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import MIGRATIONS_DIR, get_settings

_local = threading.local()
_init_lock = threading.Lock()
_registry_lock = threading.Lock()
_all_conns: list[sqlite3.Connection] = []
_initialized_paths: set[str] = set()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _configure_connection(conn: sqlite3.Connection) -> None:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA cache_size = -8000;")  # ~8MB page cache cap for 8GB RAM laptops
        conn.execute("PRAGMA temp_store = MEMORY;")
    except sqlite3.OperationalError:
        pass


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = Path(db_path or get_settings().database_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    key = str(target)

    conns: dict[str, sqlite3.Connection] = getattr(_local, "conns", {})
    conn = conns.get(key)
    if conn is None:
        conn = sqlite3.connect(str(target), check_same_thread=False, timeout=10.0)
        _configure_connection(conn)
        conns[key] = conn
        _local.conns = conns
        with _registry_lock:
            _all_conns.append(conn)
    return conn


def close_thread_connections() -> None:
    conns: dict[str, sqlite3.Connection] = getattr(_local, "conns", {})
    for conn in list(conns.values()):
        try:
            conn.close()
        except Exception:
            pass
        with _registry_lock:
            if conn in _all_conns:
                _all_conns.remove(conn)
    _local.conns = {}


def close_all_connections() -> None:
    """Close all tracked SQLite connections across threads (safe before Windows DB restore)."""
    with _registry_lock:
        for conn in list(_all_conns):
            try:
                conn.close()
            except Exception:
                pass
        _all_conns.clear()
    _local.conns = {}
    _initialized_paths.clear()


@contextmanager
def transaction(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def run_migrations(db_path: Path | None = None) -> list[str]:
    target = Path(db_path or get_settings().database_path).resolve()
    applied_now: list[str] = []
    with _init_lock:
        conn = get_connection(target)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        existing = {
            row["version"]
            for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
        }
        migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
        for mig in migration_files:
            version = mig.stem
            if version in existing:
                continue
            sql = mig.read_text(encoding="utf-8")
            conn.executescript(sql)
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, utc_now_iso()),
            )
            conn.commit()
            applied_now.append(version)
        _seed_defaults(conn)
        _initialized_paths.add(str(target))
    return applied_now


def _seed_defaults(conn: sqlite3.Connection) -> None:
    """Insert default local guest profile and curated agricultural knowledge if empty."""
    now = utc_now_iso()
    profile_count = conn.execute("SELECT COUNT(*) FROM user_profiles").fetchone()[0]
    if profile_count == 0:
        conn.execute(
            """
            INSERT INTO user_profiles (id, name, language, region, state, is_guest, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "default",
                "Farmer",
                get_settings().default_language,
                "South/Central India",
                "Telangana",
                1,
                now,
                now,
            ),
        )
        conn.commit()

    # Seed curated agricultural knowledge documents (idempotent)
    doc_count = conn.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0]
    if doc_count == 0:
        from .agriculture.seed_knowledge import SEED_DOCUMENTS

        for doc in SEED_DOCUMENTS:
            cur = conn.execute(
                """
                INSERT INTO knowledge_documents
                    (title, publisher, source_url, published_date, crop, region, category, content, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["title"],
                    doc["publisher"],
                    doc["source_url"],
                    doc["published_date"],
                    doc.get("crop", "general"),
                    doc.get("region", "India"),
                    doc.get("category", "advisory"),
                    doc["content"],
                    json.dumps(doc.get("metadata", {})),
                    now,
                ),
            )
            doc_id = cur.lastrowid
            # Chunk into manageable ~700-char paragraphs
            chunks = [c.strip() for c in doc["content"].split("\n\n") if c.strip()]
            for idx, chunk_text in enumerate(chunks):
                ccur = conn.execute(
                    """
                    INSERT INTO knowledge_chunks (document_id, chunk_index, crop, region, content, page_ref)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc_id,
                        idx,
                        doc.get("crop", "general"),
                        doc.get("region", "India"),
                        chunk_text,
                        f"section-{idx + 1}",
                    ),
                )
                chunk_id = ccur.lastrowid
                conn.execute(
                    """
                    INSERT INTO knowledge_chunks_fts (chunk_id, title, crop, region, content)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        str(chunk_id),
                        doc["title"],
                        doc.get("crop", "general"),
                        doc.get("region", "India"),
                        chunk_text,
                    ),
                )
        conn.commit()


def ensure_db_ready(db_path: Path | None = None) -> None:
    target = str(Path(db_path or get_settings().database_path).resolve())
    if target not in _initialized_paths:
        run_migrations(Path(target))


def get_app_setting(key: str, default: Any = None, db_path: Path | None = None) -> Any:
    row = get_connection(db_path).execute(
        "SELECT value_json FROM app_settings WHERE key = ?", (key,)
    ).fetchone()
    if row is None:
        return default
    try:
        return json.loads(row["value_json"])
    except Exception:
        return row["value_json"]


def set_app_setting(key: str, value: Any, db_path: Path | None = None) -> None:
    with transaction(db_path) as conn:
        conn.execute(
            """
            INSERT INTO app_settings (key, value_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
            """,
            (key, json.dumps(value, ensure_ascii=False), utc_now_iso()),
        )


def log_ai_usage(
    provider: str,
    model: str,
    task: str,
    status: str,
    latency_ms: int = 0,
    input_tokens: int = 0,
    output_tokens: int = 0,
    error_message: str = "",
    db_path: Path | None = None,
) -> None:
    try:
        with transaction(db_path) as conn:
            conn.execute(
                """
                INSERT INTO ai_usage_stats
                    (provider, model, task, status, latency_ms, input_tokens, output_tokens, error_message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    provider,
                    model,
                    task,
                    status,
                    int(latency_ms),
                    int(input_tokens),
                    int(output_tokens),
                    error_message[:500],
                    utc_now_iso(),
                ),
            )
    except Exception:
        pass


def get_db_size_bytes(db_path: Path | None = None) -> int:
    target = Path(db_path or get_settings().database_path)
    total = 0
    for suffix in ("", "-wal", "-shm"):
        p = Path(f"{target}{suffix}")
        if p.exists():
            total += p.stat().st_size
    return total
