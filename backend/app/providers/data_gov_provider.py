"""data.gov.in AGMARKNET mandi price provider with SQLite cache and CSV import fallback."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any

import httpx

from ..config import Settings
from ..database import get_connection, transaction, utc_now_iso
from ..security import redact_secrets
from . import ProviderError, ProviderNotConfiguredError


async def fetch_agmarknet_prices(
    settings: Settings,
    *,
    state: str = "",
    district: str = "",
    commodity: str = "",
    limit: int = 50,
) -> dict[str, Any]:
    if not settings.data_gov_in_api_key.strip():
        raise ProviderNotConfiguredError(
            "DATA_GOV_IN_API_KEY is not configured. Add a free key from https://www.data.gov.in/ in Settings, or import a CSV file.",
            provider="data.gov.in",
        )
    url = f"https://api.data.gov.in/resource/{settings.agmarknet_resource_id}"
    params: dict[str, Any] = {
        "api-key": settings.data_gov_in_api_key.strip(),
        "format": "json",
        "limit": min(100, max(1, limit)),
    }
    if state.strip():
        params["filters[state.keyword]"] = state.strip()
    if district.strip():
        params["filters[district]"] = district.strip()
    if commodity.strip():
        params["filters[commodity]"] = commodity.strip()

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(url, params=params)
    if resp.status_code != 200:
        raise ProviderError(
            f"data.gov.in returned HTTP {resp.status_code}: {redact_secrets(resp.text)[:250]}",
            provider="data.gov.in",
            status_code=resp.status_code,
        )
    data = resp.json()
    records = data.get("records") or []
    fetched_at = utc_now_iso()
    saved = 0
    with transaction() as conn:
        for rec in records:
            c_name = str(rec.get("commodity", "")).strip()
            m_name = str(rec.get("market", "")).strip()
            if not c_name or not m_name:
                continue
            conn.execute(
                """
                INSERT INTO market_prices
                    (commodity, market, district, state, variety, min_price, max_price, modal_price, price_unit, arrival_date, source, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(commodity, market, variety, arrival_date, source) DO UPDATE SET
                    min_price = excluded.min_price,
                    max_price = excluded.max_price,
                    modal_price = excluded.modal_price,
                    fetched_at = excluded.fetched_at
                """,
                (
                    c_name,
                    m_name,
                    str(rec.get("district", "")).strip(),
                    str(rec.get("state", "")).strip(),
                    str(rec.get("variety", "")).strip(),
                    _to_float(rec.get("min_price")),
                    _to_float(rec.get("max_price")),
                    _to_float(rec.get("modal_price")),
                    "INR/quintal",
                    str(rec.get("arrival_date", fetched_at[:10])).strip(),
                    "data.gov.in-agmarknet",
                    fetched_at,
                ),
            )
            saved += 1
    return {"fetched_records": len(records), "saved_records": saved, "source": "data.gov.in / AGMARKNET", "fetched_at": fetched_at}


def _to_float(val: Any) -> float | None:
    try:
        if val is None or str(val).strip() == "":
            return None
        return float(str(val).replace(",", "").strip())
    except ValueError:
        return None


def import_market_csv(csv_text: str) -> int:
    """Import mandi prices from an exported AGMARKNET CSV file."""
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    fetched_at = utc_now_iso()
    saved = 0
    with transaction() as conn:
        for row in reader:
            norm = {k.strip().lower().replace(" ", "_"): (v or "").strip() for k, v in row.items() if k}
            commodity = norm.get("commodity") or norm.get("crop") or ""
            market = norm.get("market") or norm.get("mandi") or ""
            if not commodity or not market:
                continue
            conn.execute(
                """
                INSERT INTO market_prices
                    (commodity, market, district, state, variety, min_price, max_price, modal_price, price_unit, arrival_date, source, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(commodity, market, variety, arrival_date, source) DO UPDATE SET
                    min_price = excluded.min_price,
                    max_price = excluded.max_price,
                    modal_price = excluded.modal_price,
                    fetched_at = excluded.fetched_at
                """,
                (
                    commodity,
                    market,
                    norm.get("district", ""),
                    norm.get("state", ""),
                    norm.get("variety", ""),
                    _to_float(norm.get("min_price") or norm.get("min_price_(rs./quintal)")),
                    _to_float(norm.get("max_price") or norm.get("max_price_(rs./quintal)")),
                    _to_float(norm.get("modal_price") or norm.get("modal_price_(rs./quintal)")),
                    "INR/quintal",
                    norm.get("arrival_date") or norm.get("price_date") or norm.get("date") or fetched_at[:10],
                    "csv-import",
                    fetched_at,
                ),
            )
            saved += 1
    return saved


def query_cached_prices(
    *,
    commodity: str = "",
    state: str = "",
    district: str = "",
    limit: int = 100,
    stale_hours: int = 24,
) -> dict[str, Any]:
    sql = "SELECT * FROM market_prices WHERE 1=1"
    params: list[Any] = []
    if commodity.strip():
        sql += " AND LOWER(commodity) LIKE ?"
        params.append(f"%{commodity.strip().lower()}%")
    if state.strip():
        sql += " AND LOWER(state) LIKE ?"
        params.append(f"%{state.strip().lower()}%")
    if district.strip():
        sql += " AND LOWER(district) LIKE ?"
        params.append(f"%{district.strip().lower()}%")
    sql += " ORDER BY arrival_date DESC, fetched_at DESC LIMIT ?"
    params.append(min(200, max(1, limit)))
    rows = [dict(r) for r in get_connection().execute(sql, params).fetchall()]
    now = datetime.now(timezone.utc)
    for r in rows:
        try:
            fetched = datetime.fromisoformat(r["fetched_at"])
            r["is_stale"] = (now - fetched).total_seconds() > stale_hours * 3600
        except Exception:
            r["is_stale"] = True
    return {"prices": rows, "count": len(rows)}
