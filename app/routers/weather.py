import httpx
from typing import Literal
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

@router.get("/now")
async def weather_now(location: str, lang: str = "zh", unit: Literal["m", "i"] = "m", request: Request = None):
    _validate_location(location)
    try:
        client = request.app.state.qweather_client
        return await client.weather_now(location, lang, unit)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")

@router.get("/hourly")
async def weather_hourly(location: str, lang: str = "zh", unit: Literal["m", "i"] = "m", request: Request = None):
    _validate_location(location)
    try:
        client = request.app.state.qweather_client
        return await client.weather_hourly(location, lang, unit)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")

@router.get("/daily")
async def weather_daily(location: str, lang: str = "zh", unit: Literal["m", "i"] = "m", request: Request = None):
    _validate_location(location)
    try:
        client = request.app.state.qweather_client
        return await client.weather_daily(location, lang, unit)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")

def _validate_location(location: str):
    try:
        lon, lat = location.split(',')
        float(lon)
        float(lat)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid location format, expected 'longitude,latitude'")
