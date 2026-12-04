from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "BioAstra API"

    APP_VERSION: str = "1.0.0"

    DEBUG: bool = True

    API_PREFIX: str = "/api"

    HOST: str = "127.0.0.1"

    PORT: int = 8000

    FRONTEND_URL: str = "http://localhost:5173"

    ML_SERVICE_URL: str = "http://127.0.0.1:8001"

    DATABASE_URL: str = "sqlite+aiosqlite:///./bioastra.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()