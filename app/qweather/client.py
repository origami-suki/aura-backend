import httpx
from app.qweather.jwt_manager import JWTManager
from app.config import settings

class QWeatherClient:
    def __init__(self, http_client: httpx.AsyncClient, jwt_manager: JWTManager):
        self.http = http_client
        self.jwt_mgr = jwt_manager
        self.api_host = settings.qweather_api_host

    async def _request(self, path: str, params: dict = None) -> dict:
        token = await self.jwt_mgr.get_token()
        resp = await self.http.get(
            f"https://{self.api_host}{path}",
            params=params,
            headers={"Authorization": f"Bearer {token}"}
        )
        resp.raise_for_status()
        return resp.json()

    async def weather_now(self, location: str, lang: str = "zh", unit: str = "m") -> dict:
        return await self._request("/v7/weather/now", {"location": location, "lang": lang, "unit": unit})

    async def weather_hourly(self, location: str, lang: str = "zh", unit: str = "m") -> dict:
        return await self._request("/v7/weather/24h", {"location": location, "lang": lang, "unit": unit})

    async def weather_daily(self, location: str, lang: str = "zh", unit: str = "m") -> dict:
        return await self._request("/v7/weather/10d", {"location": location, "lang": lang, "unit": unit})

    async def aqi_now(self, lat: float, lon: float, lang: str = "zh") -> dict:
        return await self._request(f"/airquality/v1/current/{lat}/{lon}", {"lang": lang})

    async def indices(self, location: str, type: str = "0", lang: str = "zh") -> dict:
        return await self._request("/v7/indices/1d", {"location": location, "type": type, "lang": lang})

    async def city_search(self, location: str, lang: str = "zh") -> dict:
        return await self._request("/v2/city/lookup", {"location": location, "lang": lang})
