"""Lightweight agricultural knowledge base powered by SQLite FTS5 (no vector DB)."""

from __future__ import annotations

import io
import json
from typing import Any

from ..database import get_connection, transaction, utc_now_iso
from ..security import sanitize_fts_query


def _chunk_text(text: str, max_chars: int = 750) -> list[str]:
    paragraphs = [p.strip() for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]
    chunks: list[str] = []
    for p in paragraphs:
        if len(p) <= max_chars:
            chunks.append(p)
        else:
            for start in range(0, len(p), max_chars):
                part = p[start : start + max_chars].strip()
                if part:
                    chunks.append(part)
    return chunks or [text[:max_chars].strip()]


def ingest_document(
    *,
    title: str,
    content: str,
    publisher: str = "User Curated",
    source_url: str = "",
    published_date: str = "",
    crop: str = "general",
    region: str = "India",
    category: str = "advisory",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    chunks = _chunk_text(content)
    with transaction() as conn:
        cur = conn.execute(
            """
            INSERT INTO knowledge_documents
                (title, publisher, source_url, published_date, crop, region, category, content, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title.strip(),
                publisher.strip(),
                source_url.strip(),
                published_date.strip() or now[:10],
                crop.strip().lower() or "general",
                region.strip() or "India",
                category.strip() or "advisory",
                content.strip(),
                json.dumps(metadata or {}),
                now,
            ),
        )
        doc_id = cur.lastrowid
        for idx, chunk in enumerate(chunks):
            ccur = conn.execute(
                """
                INSERT INTO knowledge_chunks (document_id, chunk_index, crop, region, content, page_ref)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (doc_id, idx, crop.strip().lower() or "general", region.strip() or "India", chunk, f"section-{idx + 1}"),
            )
            chunk_id = ccur.lastrowid
            conn.execute(
                """
                INSERT INTO knowledge_chunks_fts (chunk_id, title, crop, region, content)
                VALUES (?, ?, ?, ?, ?)
                """,
                (str(chunk_id), title.strip(), crop.strip().lower() or "general", region.strip() or "India", chunk),
            )
    return {"document_id": doc_id, "chunks_created": len(chunks), "title": title.strip()}


def extract_pdf_text(pdf_bytes: bytes, max_pages: int = 30) -> tuple[str, int]:
    """Lightweight pure-Python PDF text extraction using pypdf (no OCR binaries)."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages = reader.pages[:max_pages]
    parts: list[str] = []
    for idx, page in enumerate(pages, start=1):
        txt = (page.extract_text() or "").strip()
        if txt:
            parts.append(f"[Page {idx}]\n{txt}")
    return "\n\n".join(parts), len(reader.pages)


def search_knowledge(
    query: str,
    *,
    crop: str = "",
    region: str = "",
    limit: int = 5,
) -> list[dict[str, Any]]:
    conn = get_connection()
    fts_q = sanitize_fts_query(query)
    if not fts_q:
        return []

    sql = """
        SELECT
            c.id AS chunk_id,
            c.document_id,
            c.content,
            c.page_ref,
            c.crop,
            c.region,
            d.title,
            d.publisher,
            d.source_url,
            d.published_date,
            d.category,
            bm25(knowledge_chunks_fts) AS rank
        FROM knowledge_chunks_fts
        JOIN knowledge_chunks c ON CAST(knowledge_chunks_fts.chunk_id AS INTEGER) = c.id
        JOIN knowledge_documents d ON c.document_id = d.id
        WHERE knowledge_chunks_fts MATCH ?
    """
    params: list[Any] = [fts_q]
    if crop.strip():
        sql += " AND (LOWER(c.crop) = ? OR LOWER(c.crop) = 'general')"
        params.append(crop.strip().lower())
    if region.strip():
        sql += " AND (LOWER(c.region) LIKE ? OR LOWER(c.region) LIKE '%india%' OR LOWER(c.region) LIKE '%global%')"
        params.append(f"%{region.strip().lower()}%")
    sql += " ORDER BY rank LIMIT ?"
    params.append(min(20, max(1, limit)))

    try:
        rows = conn.execute(sql, params).fetchall()
    except Exception:
        return []

    return [
        {
            "chunk_id": r["chunk_id"],
            "document_id": r["document_id"],
            "title": r["title"],
            "publisher": r["publisher"],
            "source_url": r["source_url"],
            "published_date": r["published_date"],
            "crop": r["crop"],
            "region": r["region"],
            "page_ref": r["page_ref"],
            "snippet": r["content"][:500],
        }
        for r in rows
    ]


def list_documents() -> list[dict[str, Any]]:
    rows = get_connection().execute(
        """
        SELECT id, title, publisher, source_url, published_date, crop, region, category, created_at,
               LENGTH(content) AS char_count
        FROM knowledge_documents ORDER BY id DESC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def delete_document(doc_id: int) -> bool:
    conn = get_connection()
    chunk_ids = [
        str(r["id"])
        for r in conn.execute("SELECT id FROM knowledge_chunks WHERE document_id = ?", (doc_id,)).fetchall()
    ]
    if not chunk_ids and not conn.execute("SELECT id FROM knowledge_documents WHERE id = ?", (doc_id,)).fetchone():
        return False
    with transaction() as tconn:
        for cid in chunk_ids:
            tconn.execute("DELETE FROM knowledge_chunks_fts WHERE chunk_id = ?", (cid,))
        tconn.execute("DELETE FROM knowledge_documents WHERE id = ?", (doc_id,))
    return True
