from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    port: int = 8000
    qweather_api_host: str
    qweather_kid: str
    qweather_sub: str
    qweather_private_key_path: str
    database_path: str = "/app/data/aura.db"

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
