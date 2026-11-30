"""Fetch data from external REST APIs (both are free and need no API key).

* Open-Meteo      - current weather for Visakhapatnam   https://open-meteo.com
* disease.sh      - COVID-19 statistics for India       https://disease.sh

Every call has a timeout, is cached for 10 minutes (so the page is fast and the APIs are not hammered)
and never raises: if the API is down the page shows a friendly message instead of crashing.
"""
import logging
from datetime import datetime, timezone

import requests
from django.core.cache import cache

log = logging.getLogger(__name__)
TIMEOUT = 6  # seconds
CACHE_SECONDS = 600

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
COVID_URL = "https://disease.sh/v3/covid-19/countries/India"

# WMO weather codes used by Open-Meteo -> readable text
WEATHER_CODES = {0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Fog",
                 51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 61: "Light rain", 63: "Rain",
                 65: "Heavy rain", 80: "Rain showers", 81: "Rain showers", 82: "Violent showers",
                 95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with hail"}


def _get_json(url, params=None):
    resp = requests.get(url, params=params, timeout=TIMEOUT, headers={"User-Agent": "RKHospital/1.0"})
    resp.raise_for_status()
    return resp.json()


def get_weather():
    """Return {'ok': True, ...} or {'ok': False, 'error': '...'}."""
    cached = cache.get("ext_weather")
    if cached:
        return cached
    try:
        data = _get_json(WEATHER_URL, {"latitude": 17.6868, "longitude": 83.2185, "timezone": "Asia/Kolkata",
                                       "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"})
        cur = data["current"]
        result = {"ok": True, "city": "Visakhapatnam", "temperature": cur["temperature_2m"],
                  "humidity": cur["relative_humidity_2m"], "wind": cur["wind_speed_10m"],
                  "condition": WEATHER_CODES.get(cur["weather_code"], "Unknown"), "time": cur["time"]}
    except (requests.RequestException, KeyError, ValueError) as exc:
        log.warning("Weather API failed: %s", exc)
        return {"ok": False, "error": "Weather service is not reachable right now. Please try again later."}
    cache.set("ext_weather", result, CACHE_SECONDS)
    return result


def get_covid_india():
    cached = cache.get("ext_covid")
    if cached:
        return cached
    try:
        d = _get_json(COVID_URL)
        result = {"ok": True, "cases": d["cases"], "today_cases": d["todayCases"], "deaths": d["deaths"],
                  "recovered": d["recovered"], "active": d["active"], "tests": d["tests"],
                  "updated": datetime.fromtimestamp(d["updated"] / 1000, tz=timezone.utc)}  # API gives Unix milliseconds
    except (requests.RequestException, KeyError, ValueError) as exc:
        log.warning("COVID API failed: %s", exc)
        return {"ok": False, "error": "Health statistics are not reachable right now. Please try again later."}
    cache.set("ext_covid", result, CACHE_SECONDS)
    return result
