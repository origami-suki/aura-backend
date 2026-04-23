import aiosqlite
from app.config import settings

async def init_db():
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_locations (
                device_id  TEXT PRIMARY KEY,
                longitude  REAL NOT NULL,
                latitude   REAL NOT NULL,
                city_name  TEXT,
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        await db.commit()

async def get_db():
    async with aiosqlite.connect(settings.database_path) as db:
        db.row_factory = aiosqlite.Row
        yield db
