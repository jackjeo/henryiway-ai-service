from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"

    REDIS_URL: str = "redis://localhost:6379/0"
    POSTGRES_URL: str = "postgresql+asyncpg://user:pass@localhost:5432/henryiway"
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "henryiway_regulations"

    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()
