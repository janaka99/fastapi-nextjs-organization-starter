from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    # Automatically read from a .env file
    model_config = SettingsConfigDict(
        env_file= ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_name: str = "Agentic Starter"
    app_env: str = "local"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    debug: bool = True

    # LLM
    openai_api_key: str 

    # Auth & Database
    secret_key: str = "default-insecure-secret"
    database_url: str = "sqlite+aiosqlite:///./app.db"
    mongodb_url: str = ""
    redis_url: str = "redis://redis:6379/0"

    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
    ]

    # --- Auth placeholders (filled in properly in Part C) ---
    jwt_secret_key: str = "change-me-in-env-file"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30

    email_verification_expire_hours: int = 24
    


    
@lru_cache
def get_settings() -> Settings:
    return Settings()