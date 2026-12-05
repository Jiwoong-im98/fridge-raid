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
    ollama_num_ctx: int = 4096  # 03 측정으로 확정 (TRD 3.5)
    # 인식 출력 토큰 상한. 3B 모델이 같은 이름을 반복하는 루프를 끊는다 (03 D-06)
    recognize_num_predict: int = 1024

    # 프롬프트 버전 (app/prompts/<버전>.txt). 03 측정에서 고른 값
    recognize_prompt: str = "recognize_v3"
    generate_prompt: str = "generate_v1"

    seed_dir: str = ""  # 비우면 /app/seed → 저장소 app/db/seed 순서로 찾는다 (TRD 6.3)
    min_match_rate: float = 0.5  # D-03 표시 최소 일치율 (POL-MATCH-04)
    max_results: int = 10  # POL-MATCH-05
    upload_dir: str = "uploads"  # 컨테이너에서는 /app/uploads (docker-compose 볼륨)

    max_upload_mb: int = 10
    min_match_rate: float = 0.5

    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
