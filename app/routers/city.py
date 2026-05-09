import httpx
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

@router.get("/search")
async def city_search(location: str, lang: str = "zh", request: Request = None):
    try:
        client = request.app.state.qweather_client
        return await client.city_search(location, lang)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")
