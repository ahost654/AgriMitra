"""Weather intelligence API powered by Open-Meteo with SQLite caching."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from ..config import get_settings
from ..providers import ProviderError
from ..providers.open_meteo_provider import fetch_weather

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("")
async def get_weather(
    lat: float = Query(default=17.385, ge=-90, le=90, description="Latitude (defaults to Hyderabad, India)"),
    lon: float = Query(default=78.4867, ge=-180, le=180, description="Longitude"),
    refresh: bool = Query(default=False),
) -> dict[str, Any]:
    try:
        return await fetch_weather(lat, lon, get_settings(), force_refresh=refresh)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
