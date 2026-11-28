from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    PROJECT_NAME: str = "Alkitab Data API"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./app.db"
    CORS_ORIGINS: list[str] = ["*"]

    LLM_BASE_URL: str = "http://168.110.205.75:20128/v1"
    LLM_API_KEY: str = "sk-299e94e750c79687-9sih7n-3cc91fef"
    LLM_MODEL: str = "BLIP-Text"


settings = Settings()
