"""Security helpers: secret masking, redaction, path traversal guard, password hashing."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import re
import secrets
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"gsk_[0-9A-Za-z_\-]{20,}"),
    re.compile(r"hf_[0-9A-Za-z_\-]{20,}"),
    re.compile(r"(api[_-]?key|authorization|bearer|token)=([^&\s\"']+)", re.IGNORECASE),
]


def mask_secret(value: str | None) -> str:
    """Return a masked preview of a secret without exposing the full value."""
    if not value:
        return ""
    v = value.strip()
    if len(v) <= 6:
        return "••••••"
    return f"{v[:3]}••••{v[-3:]}"


def redact_secrets(text: str) -> str:
    """Redact common API key patterns from error messages and logs."""
    if not text:
        return ""
    redacted = text
    for idx, pat in enumerate(SECRET_PATTERNS):
        if idx < 3:
            redacted = pat.sub("[REDACTED_KEY]", redacted)
        else:
            redacted = pat.sub(r"\1=[REDACTED]", redacted)
    return redacted


def safe_resolve_child(base_dir: Path, filename: str) -> Path:
    """Prevent path traversal by ensuring resolved target lives strictly inside base_dir."""
    if not filename or "\x00" in filename:
        raise ValueError("Invalid filename.")
    cleaned = filename.replace("\\", "/").strip()
    if "/" in cleaned or cleaned in {".", ".."}:
        # Only allow single path segment unless explicitly validated relative
        candidate = (base_dir / cleaned).resolve()
    else:
        candidate = (base_dir / cleaned).resolve()
    base_resolved = base_dir.resolve()
    if base_resolved != candidate and base_resolved not in candidate.parents:
        raise ValueError("Access outside allowed directory is blocked.")
    return candidate


def validate_external_url(url: str, allow_http_local: bool = False) -> str:
    """Basic SSRF guard for user-supplied optional remote endpoints."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"https", "http"}:
        raise ValueError("Only http/https URLs are permitted.")
    if parsed.scheme == "http" and not allow_http_local:
        raise ValueError("HTTPS is required for external endpoints.")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("Missing hostname.")
    if not allow_http_local:
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            raise ValueError("Local/internal hostnames are blocked.")
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
                raise ValueError("Private or loopback IP addresses are blocked.")
        except ValueError as exc:
            # Hostname is not a literal IP (normal case) unless it was our block message
            if "blocked" in str(exc):
                raise
    return url.strip()


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a local user password using PBKDF2-HMAC-SHA256 (stdlib, zero extra deps)."""
    if not salt:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt, expected = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        candidate = hash_password(password, salt=salt).split("$", 2)[2]
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def sanitize_fts_query(query: str) -> str:
    """Convert arbitrary user text into a safe SQLite FTS5 query string."""
    stopwords = {"and", "or", "not", "near"}
    tokens = re.findall(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", query, flags=re.UNICODE)
    filtered = [t for t in tokens if len(t) >= 2 and t.lower() not in stopwords][:10]
    if not filtered:
        return ""
    return " OR ".join(f'"{t}"*' for t in filtered)


def sanitize_dict_secrets(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a dict with sensitive fields masked."""
    out: dict[str, Any] = {}
    for k, v in data.items():
        kl = k.lower()
        if isinstance(v, str) and any(s in kl for s in ("key", "token", "secret", "password")):
            out[k] = mask_secret(v)
        elif isinstance(v, dict):
            out[k] = sanitize_dict_secrets(v)
        else:
            out[k] = v
    return out
