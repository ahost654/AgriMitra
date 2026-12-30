"""Open-Meteo weather intelligence provider with SQLite caching and agricultural advisories."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from ..config import Settings
from ..database import get_connection, transaction, utc_now_iso
from . import ProviderError

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def build_agricultural_advisories(data: dict[str, Any]) -> list[dict[str, str]]:
    advisories: list[dict[str, str]] = []
    current = data.get("current") or {}
    daily = data.get("daily") or {}

    temp = current.get("temperature_2m")
    wind = current.get("wind_speed_10m")
    humidity = current.get("relative_humidity_2m")
    rain_probs = daily.get("precipitation_probability_max") or []
    rain_sums = daily.get("precipitation_sum") or []
    et0_list = daily.get("et0_fao_evapotranspiration") or []

    next_24h_rain = float(rain_sums[0]) if rain_sums else 0.0
    next_24h_prob = float(rain_probs[0]) if rain_probs else 0.0
    today_et0 = float(et0_list[0]) if et0_list else None

    if next_24h_rain >= 10 or next_24h_prob >= 70:
        advisories.append({
            "type": "rain",
            "title": "Rain Precaution",
            "advice": f"Significant rain expected (~{next_24h_rain:.1f} mm, {next_24h_prob:.0f}% chance). Delay irrigation and avoid foliar spraying; clear field drains.",
        })
    elif today_et0 is not None and today_et0 >= 5.5:
        advisories.append({
            "type": "irrigation",
            "title": "High Evapotranspiration",
            "advice": f"Reference ET₀ is {today_et0:.1f} mm/day. Monitor sensitive crops closely for moisture stress during flowering or fruiting.",
        })

    if temp is not None and float(temp) >= 36:
        advisories.append({
            "type": "heat",
            "title": "Heat Stress Alert",
            "advice": f"Current temperature is {temp}°C. Prefer irrigation early morning or late evening; avoid spraying in midday heat.",
        })

    if wind is not None:
        w = float(wind)
        if w > 15:
            advisories.append({
                "type": "spraying",
                "title": "Unsuitable for Spraying",
                "advice": f"Wind speed is {w:.1f} km/h (>15 km/h drift risk). Wait for calmer conditions before spraying.",
            })
        elif next_24h_prob < 40 and (temp is None or float(temp) < 33):
            advisories.append({
                "type": "spraying",
                "title": "Favorable Spraying Window",
                "advice": f"Moderate wind ({w:.1f} km/h) and low rain chance ({next_24h_prob:.0f}%). Early morning or evening is usually suitable if ETL warrants treatment.",
            })

    if humidity is not None and float(humidity) >= 82:
        advisories.append({
            "type": "disease_watch",
            "title": "Humidity Disease Watch",
            "advice": f"Relative humidity is high ({humidity}%). Inspect crops closely for fungal diseases (blight, blast, mildew).",
        })

    if not advisories:
        advisories.append({
            "type": "general",
            "title": "Normal Field Conditions",
            "advice": "No major weather warnings in current reading. Continue routine soil moisture and pest scouting.",
        })
    return advisories


async def fetch_weather(
    latitude: float,
    longitude: float,
    settings: Settings,
    *,
    force_refresh: bool = False,
) -> dict[str, Any]:
    lat = round(float(latitude), 3)
    lon = round(float(longitude), 3)
    cache_key = f"open-meteo:{lat}:{lon}"
    now = datetime.now(timezone.utc)

    conn = get_connection()
    row = conn.execute(
        "SELECT payload_json, fetched_at, expires_at FROM weather_cache WHERE cache_key = ?",
        (cache_key,),
    ).fetchone()

    if row and not force_refresh:
        try:
            expires_at = datetime.fromisoformat(row["expires_at"])
            if expires_at > now:
                payload = json.loads(row["payload_json"])
                payload["cached"] = True
                payload["stale"] = False
                return payload
        except Exception:
            pass

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code",
        "hourly": "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation,wind_speed_10m,et0_fao_evapotranspiration",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,et0_fao_evapotranspiration",
        "forecast_days": 7,
        "timezone": settings.default_timezone or "Asia/Kolkata",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(OPEN_METEO_URL, params=params)
        if resp.status_code != 200:
            raise ProviderError(f"Open-Meteo returned HTTP {resp.status_code}", provider="open-meteo", status_code=resp.status_code)
        raw = resp.json()
        fetched_at = utc_now_iso()
        expires_at = (now + timedelta(minutes=settings.weather_cache_ttl_minutes)).replace(microsecond=0).isoformat()
        result = {
            "source": "Open-Meteo (https://open-meteo.com/)",
            "latitude": raw.get("latitude", lat),
            "longitude": raw.get("longitude", lon),
            "timezone": raw.get("timezone", settings.default_timezone),
            "fetched_at": fetched_at,
            "current": raw.get("current", {}),
            "current_units": raw.get("current_units", {}),
            "hourly": {
                k: v[:24] if isinstance(v, list) else v
                for k, v in (raw.get("hourly") or {}).items()
            },
            "daily": raw.get("daily", {}),
            "daily_units": raw.get("daily_units", {}),
            "advisories": build_agricultural_advisories(raw),
            "cached": False,
            "stale": False,
        }
        with transaction() as tconn:
            tconn.execute(
                """
                INSERT INTO weather_cache (cache_key, latitude, longitude, payload_json, fetched_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    fetched_at = excluded.fetched_at,
                    expires_at = excluded.expires_at
                """,
                (cache_key, lat, lon, json.dumps(result), fetched_at, expires_at),
            )
            # Prune old cache entries to stay within bounded size
            tconn.execute(
                """
                DELETE FROM weather_cache WHERE cache_key NOT IN (
                    SELECT cache_key FROM weather_cache ORDER BY fetched_at DESC LIMIT ?
                )
                """,
                (max(10, settings.max_cache_entries),),
            )
        return result
    except Exception as exc:
        if row:
            payload = json.loads(row["payload_json"])
            payload["cached"] = True
            payload["stale"] = True
            payload["warning"] = f"Showing last cached weather ({row['fetched_at']}); live fetch failed: {exc}"
            return payload
        raise ProviderError(f"Unable to fetch live weather and no cached data exists: {exc}", provider="open-meteo")
