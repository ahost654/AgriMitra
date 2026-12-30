"""Interactive AI chat, streaming SSE, conversation history, and persistent memory endpoints."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..config import get_settings
from ..database import get_connection, transaction, utc_now_iso
from ..schemas import ChatMessageRequest, MemoryUpsertRequest
from ..services.ai_orchestrator import AIOrchestrator
from ..services.image_service import load_image_bytes
from ..services.memory_service import (
    build_bounded_messages,
    build_system_prompt,
    delete_memory,
    estimate_tokens,
    list_memories,
    refresh_conversation_summary,
    upsert_memory,
)

router = APIRouter(prefix="/api", tags=["chat"])


@router.get("/conversations")
def list_conversations(q: str = Query(default="")) -> dict[str, Any]:
    conn = get_connection()
    if q.strip():
        like = f"%{q.strip().lower()}%"
        rows = conn.execute(
            """
            SELECT DISTINCT c.* FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            WHERE LOWER(c.title) LIKE ? OR LOWER(m.content) LIKE ?
            ORDER BY c.updated_at DESC LIMIT 50
            """,
            (like, like),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT 50"
        ).fetchall()
    return {"conversations": [dict(r) for r in rows]}


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> dict[str, Any]:
    conn = get_connection()
    conv = conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = conn.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
        (conversation_id,),
    ).fetchall()
    parsed_msgs = []
    for m in msgs:
        d = dict(m)
        d["image_ids"] = json.loads(d.pop("image_ids_json", "[]") or "[]")
        d["citations"] = json.loads(d.pop("citations_json", "[]") or "[]")
        parsed_msgs.append(d)
    return {"conversation": dict(conv), "messages": parsed_msgs}


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str) -> dict[str, Any]:
    with transaction() as conn:
        cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True, "id": conversation_id}


def _sse(event_type: str, payload: dict[str, Any]) -> str:
    return f"data: {json.dumps({'type': event_type, **payload}, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
async def chat_stream(req: ChatMessageRequest) -> StreamingResponse:
    settings = get_settings()
    now = utc_now_iso()
    conv_id = req.conversation_id or str(uuid.uuid4())
    title = req.message.strip().replace("\n", " ")[:60] or "New Chat"

    with transaction() as conn:
        exists = conn.execute("SELECT id FROM conversations WHERE id = ?", (conv_id,)).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO conversations (id, profile_id, title, language, mode, farm_id, created_at, updated_at)
                VALUES (?, 'default', ?, ?, ?, ?, ?, ?)
                """,
                (conv_id, title, req.language, req.mode, req.farm_id, now, now),
            )
        else:
            conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conv_id))

        user_msg_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO messages (id, conversation_id, role, content, image_ids_json, tokens_est, created_at)
            VALUES (?, ?, 'user', ?, ?, ?, ?)
            """,
            (user_msg_id, conv_id, req.message, json.dumps(req.image_ids), estimate_tokens(req.message), now),
        )

    loaded_images: list[tuple[bytes, str]] = []
    for img_id in req.image_ids[:4]:
        try:
            b, mime, _ = load_image_bytes(img_id, settings)
            loaded_images.append((b, mime))
        except FileNotFoundError:
            pass

    system_prompt, citations = build_system_prompt(
        language=req.language,
        farm_id=req.farm_id,
        query_for_rag=req.message,
        mode=req.mode,
    )
    bounded_messages = build_bounded_messages(
        conv_id,
        system_prompt=system_prompt,
        max_messages=settings.max_context_messages,
    )
    orchestrator = AIOrchestrator(settings)

    async def event_generator():
        yield _sse("start", {"conversation_id": conv_id, "citations": citations})
        provider_used = ""
        model_used = ""
        collected: list[str] = []
        had_error = False

        async for evt in orchestrator.chat_stream(
            bounded_messages,
            images=loaded_images or None,
            preferred_provider=req.provider,
            model=req.model,
            max_tokens=req.max_tokens,
        ):
            etype = evt.get("type")
            if etype == "meta":
                provider_used = evt.get("provider", "")
                model_used = evt.get("model", "")
                yield _sse("meta", {"provider": provider_used, "model": model_used})
            elif etype == "token":
                t = evt.get("text", "")
                collected.append(t)
                yield _sse("token", {"text": t})
            elif etype == "error":
                had_error = True
                yield _sse("error", {"message": evt.get("message", "AI provider error.")})

        full_text = "".join(collected).strip()
        if full_text:
            assistant_id = str(uuid.uuid4())
            with transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO messages
                        (id, conversation_id, role, content, provider, model, citations_json, tokens_est, created_at)
                    VALUES (?, ?, 'assistant', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        assistant_id,
                        conv_id,
                        full_text,
                        provider_used,
                        model_used,
                        json.dumps(citations, ensure_ascii=False),
                        estimate_tokens(full_text),
                        utc_now_iso(),
                    ),
                )
                conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (utc_now_iso(), conv_id))
            refresh_conversation_summary(conv_id)
            yield _sse("done", {"message_id": assistant_id, "provider": provider_used, "model": model_used, "error": had_error})
        else:
            yield _sse("done", {"message_id": None, "provider": provider_used, "model": model_used, "error": True})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/memory")
def get_memories() -> dict[str, Any]:
    return {"memories": list_memories()}


@router.post("/memory")
def add_memory(req: MemoryUpsertRequest) -> dict[str, Any]:
    return {"memory": upsert_memory(req.category, req.memory_key, req.memory_value)}


@router.delete("/memory/{memory_id}")
def remove_memory(memory_id: str) -> dict[str, Any]:
    if not delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory item not found.")
    return {"deleted": True}
