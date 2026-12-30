"""Lightweight image upload, compression, deduplication, and safety service."""

from __future__ import annotations

import hashlib
import io
import uuid
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from ..config import Settings
from ..database import get_connection, transaction, utc_now_iso
from ..security import safe_resolve_child

# Decompression bomb guard (~25 MP max)
Image.MAX_IMAGE_PIXELS = 25_000_000

ALLOWED_FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}


def process_and_store_image(
    raw_bytes: bytes,
    settings: Settings,
    *,
    purpose: str = "general",
) -> dict[str, Any]:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if not raw_bytes:
        raise ValueError("Uploaded image is empty.")
    if len(raw_bytes) > max_bytes:
        raise ValueError(f"Image exceeds max upload size of {settings.max_upload_mb} MB.")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_FORMATS:
                raise ValueError("Unsupported image format. Please upload JPEG, PNG, or WebP.")
            # Respect EXIF orientation, then strip metadata by re-encoding
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            elif img.mode == "L":
                img = img.convert("RGB")

            max_dim = settings.max_image_dimension
            if max(img.size) > max_dim:
                img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

            out_buf = io.BytesIO()
            img.save(out_buf, format="JPEG", quality=settings.jpeg_quality, optimize=True)
            compressed = out_buf.getvalue()
            width, height = img.size
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Invalid or corrupted image file: {exc}") from exc

    sha256 = hashlib.sha256(compressed).hexdigest()
    conn = get_connection()
    existing = conn.execute(
        "SELECT * FROM image_references WHERE sha256 = ?", (sha256,)
    ).fetchone()
    if existing:
        return dict(existing)

    image_id = str(uuid.uuid4())
    filename = f"{image_id}.jpg"
    dest = safe_resolve_child(settings.upload_directory, filename)
    dest.write_bytes(compressed)

    record = {
        "id": image_id,
        "sha256": sha256,
        "filename": filename,
        "mime_type": "image/jpeg",
        "width": width,
        "height": height,
        "size_bytes": len(compressed),
        "purpose": purpose,
        "created_at": utc_now_iso(),
    }
    with transaction() as tconn:
        tconn.execute(
            """
            INSERT INTO image_references (id, sha256, filename, mime_type, width, height, size_bytes, purpose, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"],
                record["sha256"],
                record["filename"],
                record["mime_type"],
                record["width"],
                record["height"],
                record["size_bytes"],
                record["purpose"],
                record["created_at"],
            ),
        )
    return record


def load_image_bytes(image_id: str, settings: Settings) -> tuple[bytes, str, dict[str, Any]]:
    row = get_connection().execute(
        "SELECT * FROM image_references WHERE id = ?", (image_id,)
    ).fetchone()
    if not row:
        raise FileNotFoundError(f"Image '{image_id}' not found.")
    path: Path = safe_resolve_child(settings.upload_directory, row["filename"])
    if not path.exists():
        raise FileNotFoundError(f"Image file missing on disk for '{image_id}'.")
    return path.read_bytes(), row["mime_type"], dict(row)


def delete_image(image_id: str, settings: Settings) -> bool:
    conn = get_connection()
    row = conn.execute("SELECT filename FROM image_references WHERE id = ?", (image_id,)).fetchone()
    if not row:
        return False
    try:
        path = safe_resolve_child(settings.upload_directory, row["filename"])
        if path.exists():
            path.unlink()
    except Exception:
        pass
    with transaction() as tconn:
        tconn.execute("DELETE FROM image_references WHERE id = ?", (image_id,))
    return True
