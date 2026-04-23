from fastapi import Header, HTTPException
from app.database import get_db

async def get_device_id(x_device_id: str = Header(..., alias="X-Device-ID")) -> str:
    if not x_device_id:
        raise HTTPException(status_code=400, detail="X-Device-ID header is required")
    return x_device_id
