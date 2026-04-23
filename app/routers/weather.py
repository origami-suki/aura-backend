from fastapi import APIRouter, HTTPException, Request
from app.qweather.client import QWeatherClient

router = APIRouter()

@router.get("/now")
async def weather_now(location: str, lang: str = "zh", unit: str = "m", request: Request = None):
    try:
        client: QWeatherClient = request.app.state.qweather_client
        return await client.weather_now(location, lang, unit)
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream QWeather API error")

@router.get("/hourly")
async def weather_hourly(location: str, lang: str = "zh", unit: str = "m", request: Request = None):
    try:
        client: QWeatherClient = request.app.state.qweather_client
        return await client.weather_hourly(location, lang, unit)
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream QWeather API error")

@router.get("/daily")
async def weather_daily(location: str, lang: str = "zh", unit: str = "m", request: Request = None):
    try:
        client: QWeatherClient = request.app.state.qweather_client
        return await client.weather_daily(location, lang, unit)
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream QWeather API error")
