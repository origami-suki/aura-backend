from contextlib import asynccontextmanager
from fastapi import FastAPI
import httpx
from app.database import init_db
from app.qweather.jwt_manager import JWTManager
from app.qweather.client import QWeatherClient
from app.routers import user, weather, aqi, indices, city

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    http_client = httpx.AsyncClient(timeout=30.0)
    jwt_manager = JWTManager()
    app.state.qweather_client = QWeatherClient(http_client, jwt_manager)
    yield
    await http_client.aclose()

app = FastAPI(title="Aura Weather API", version="1.0.0", lifespan=lifespan)

app.include_router(user.router, prefix="/api/v1/user", tags=["user"])
app.include_router(weather.router, prefix="/api/v1/weather", tags=["weather"])
app.include_router(aqi.router, prefix="/api/v1/aqi", tags=["aqi"])
app.include_router(indices.router, prefix="/api/v1/indices", tags=["indices"])
app.include_router(city.router, prefix="/api/v1/city", tags=["city"])
