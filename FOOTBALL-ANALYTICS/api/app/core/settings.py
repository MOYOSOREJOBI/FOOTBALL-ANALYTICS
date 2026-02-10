from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://fpl:fpl_secret@db:5432/fpl_analytics"
    DATABASE_URL_SYNC: str = "postgresql://fpl:fpl_secret@db:5432/fpl_analytics"
    LOG_LEVEL: str = "info"
    MODEL_ARTIFACTS_PATH: str = "/app/model_artifacts"
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    FPL_BASE_URL: str = "https://fantasy.premierleague.com/api"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    WORKER_POLL_INTERVAL: int = 5

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    class Config:
        env_file = ".env"


settings = Settings()
