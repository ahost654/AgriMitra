"""Market intelligence API (data.gov.in AGMARKNET + CSV import fallback)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile

from ..config import get_settings
from ..providers import ProviderError
from ..providers.data_gov_provider import (
    export_market_csv,
    fetch_agmarknet_prices,
    import_market_csv,
    market_csv_template,
    query_cached_prices,
)

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/prices")
def get_cached_prices(
    commodity: str = Query(default=""),
    state: str = Query(default=""),
    district: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=200),
) -> dict[str, Any]:
    s = get_settings()
    return query_cached_prices(
        commodity=commodity,
        state=state,
        district=district,
        limit=limit,
        stale_hours=s.market_cache_ttl_hours,
    )


@router.post("/refresh")
async def refresh_live_prices(
    state: str = Query(default=""),
    district: str = Query(default=""),
    commodity: str = Query(default=""),
    limit: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    try:
        return await fetch_agmarknet_prices(
            get_settings(), state=state, district=district, commodity=commodity, limit=limit
        )
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/import-csv")
async def import_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV exceeds 5 MB limit.")
    try:
        text = raw.decode("utf-8", errors="replace")
        count = import_market_csv(text)
        return {"imported": count, "source": "csv-import"}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"CSV import failed: {exc}")


@router.get("/export-csv")
async def export_csv(
    commodity: str = Query(default=""),
    state: str = Query(default=""),
    district: str = Query(default=""),
    limit: int = Query(default=200, ge=1, le=200),
    live: bool = Query(default=False),
) -> Response:
    if live:
        try:
            res = await fetch_agmarknet_prices(
                get_settings(),
                state=state,
                district=district,
                commodity=commodity,
                limit=min(100, limit),
                response_format="csv",
            )
            csv_body = res.get("csv_text") or export_market_csv(
                commodity=commodity, state=state, district=district, limit=limit
            )
        except ProviderError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
    else:
        csv_body = export_market_csv(
            commodity=commodity, state=state, district=district, limit=limit
        )
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="market_prices.csv"'},
    )


@router.get("/template-csv")
def download_csv_template() -> Response:
    return Response(
        content=market_csv_template(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="market_prices_template.csv"'},
    )
