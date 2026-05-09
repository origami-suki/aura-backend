import httpx
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

@router.get("/now")
async def aqi_now(location: str, lang: str = "zh", request: Request = None):
    try:
        lon, lat = location.split(',')
        client = request.app.state.qweather_client
        return await client.aqi_now(float(lat), float(lon), lang)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid location format, expected 'longitude,latitude'")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")
