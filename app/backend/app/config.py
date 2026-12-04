from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경 변수 설정 (TRD 8.3). 값은 .env 에서 읽는다."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://fridge:fridge@localhost:5432/fridge"

    ollama_base_url: str = "http://localhost:11434"
    vision_model: str = "qwen2.5vl:3b"
    text_model: str = ""
    ollama_keep_alive: str = "30s"
    llm_timeout_sec: int = 60

    max_upload_mb: int = 10
    min_match_rate: float = 0.5

    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
