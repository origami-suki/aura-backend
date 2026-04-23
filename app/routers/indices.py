from fastapi import APIRouter, HTTPException, Request

router = APIRouter()

@router.get("")
async def indices(location: str, type: str = "0", lang: str = "zh", request: Request = None):
    try:
        client = request.app.state.qweather_client
        return await client.indices(location, type, lang)
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream QWeather API error")
