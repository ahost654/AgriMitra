"""Agricultural knowledge base endpoints (SQLite FTS5 search + text/PDF ingestion)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from ..schemas import KnowledgeIngestRequest
from ..services.knowledge_service import (
    delete_document,
    extract_pdf_text,
    ingest_document,
    list_documents,
    search_knowledge,
)

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/search")
def search(
    q: str = Query(..., min_length=1),
    crop: str = Query(default=""),
    region: str = Query(default=""),
    limit: int = Query(default=6, ge=1, le=20),
) -> dict[str, Any]:
    return {"results": search_knowledge(q, crop=crop, region=region, limit=limit)}


@router.get("/documents")
def documents() -> dict[str, Any]:
    return {"documents": list_documents()}


@router.post("/ingest")
def ingest(req: KnowledgeIngestRequest) -> dict[str, Any]:
    return ingest_document(
        title=req.title,
        content=req.content,
        publisher=req.publisher,
        source_url=req.source_url,
        published_date=req.published_date,
        crop=req.crop,
        region=req.region,
        category=req.category,
    )


@router.post("/ingest-pdf")
async def ingest_pdf(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    publisher: str = Form(default="Uploaded PDF"),
    crop: str = Form(default="general"),
    region: str = Form(default="India"),
) -> dict[str, Any]:
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF exceeds 10 MB limit.")
    try:
        text, page_count = extract_pdf_text(raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unable to extract text from PDF: {exc}")
    if not text.strip():
        raise HTTPException(status_code=400, detail="PDF appears to contain scanned images without embedded text (local OCR is not installed).")
    doc_title = title.strip() or (file.filename or "Agricultural PDF")
    res = ingest_document(
        title=doc_title,
        content=text,
        publisher=publisher,
        crop=crop,
        region=region,
        category="pdf_reference",
        metadata={"pages": page_count, "filename": file.filename or ""},
    )
    return {**res, "pages_total": page_count}


@router.delete("/documents/{doc_id}")
def remove_doc(doc_id: int) -> dict[str, Any]:
    if not delete_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": True}
