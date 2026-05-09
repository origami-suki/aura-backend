from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.dependencies import get_device_id
from app.database import get_db
import aiosqlite

router = APIRouter()

class LocationInput(BaseModel):
    longitude: float = Field(..., ge=-180, le=180)
    latitude: float = Field(..., ge=-90, le=90)
    city_name: str | None = None

class LocationResponse(BaseModel):
    device_id: str
    longitude: float
    latitude: float
    city_name: str | None
    updated_at: str

@router.post("/location")
async def save_location(
    location: LocationInput,
    device_id: str = Depends(get_device_id),
    db: aiosqlite.Connection = Depends(get_db)
):
    await db.execute(
        """INSERT OR REPLACE INTO user_locations (device_id, longitude, latitude, city_name, updated_at)
           VALUES (?, ?, ?, ?, datetime('now'))""",
        (device_id, location.longitude, location.latitude, location.city_name)
    )
    await db.commit()
    return {"message": "ok"}

@router.get("/location", response_model=LocationResponse)
async def get_location(
    device_id: str = Depends(get_device_id),
    db: aiosqlite.Connection = Depends(get_db)
):
    async with db.execute(
        "SELECT device_id, longitude, latitude, city_name, updated_at FROM user_locations WHERE device_id = ?",
        (device_id,)
    ) as cursor:
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="No location found for this device")
        return {
            "device_id": row["device_id"],
            "longitude": row["longitude"],
            "latitude": row["latitude"],
            "city_name": row["city_name"],
            "updated_at": row["updated_at"]
        }
