import httpx
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

@router.get("")
async def indices(location: str, type: str = "0", lang: str = "zh", request: Request = None):
    _validate_location(location)
    try:
        client = request.app.state.qweather_client
        return await client.indices(location, type, lang)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")

def _validate_location(location: str):
    try:
        lon, lat = location.split(',')
        float(lon)
        float(lat)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid location format, expected 'longitude,latitude'")
