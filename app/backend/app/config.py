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
    # D-08: 인식이 끝난 뒤 DB 후보가 3개 미만이면 텍스트 모델을 미리 올려 둔다 (재부팅 뒤 첫 생성 지연 대응)
    warmup_text_model: bool = True
    warmup_keep_alive: str = "5m"  # 사용자가 재료를 고치는 동안 내려가지 않게
    llm_timeout_sec: int = 60
    ollama_num_ctx: int = 4096  # 03 측정으로 확정 (TRD 3.5)
    # 인식 출력 토큰 상한. 3B 모델이 같은 이름을 반복하는 루프를 끊는다 (03 D-06)
    recognize_num_predict: int = 1024

    # 프롬프트 버전 (app/prompts/<버전>.txt). 03 측정에서 고른 값
    recognize_prompt: str = "recognize_v3"
    generate_prompt: str = "generate_v3"  # 08: 어울리는 재료만, 단계 재료는 목록에 (generate_v1 → v3)

    seed_dir: str = ""  # 비우면 /app/seed → 저장소 app/db/seed 순서로 찾는다 (TRD 6.3)
    min_match_rate: float = 0.5  # D-03 표시 최소 일치율 (POL-MATCH-04)
    max_results: int = 10  # POL-MATCH-05
    upload_dir: str = "uploads"  # 컨테이너에서는 /app/uploads (docker-compose 볼륨)

    max_upload_mb: int = 10
    photo_retention_days: int = 30  # D-05 사진 보관 기간. 0 이면 지우지 않는다 (POL-IMG-02)

    cors_origins: str = "http://localhost:3000"
    # 같은 와이파이의 휴대폰에서 PC 주소로 접속할 수 있게 사설 IP(192.168·10·172.16~31)의 3000 포트를 허용한다.
    # 로컬 전용 앱이라 공인 주소는 허용하지 않는다. false 면 CORS_ORIGINS 만 쓴다
    cors_allow_lan: bool = True

    @property
    def cors_origin_regex(self) -> str | None:
        if not self.cors_allow_lan:
            return None
        octet = r"\d{1,3}"
        private = rf"192\.168\.{octet}\.{octet}|10\.{octet}\.{octet}\.{octet}|172\.(1[6-9]|2\d|3[01])\.{octet}\.{octet}"
        return rf"^http://(localhost|127\.0\.0\.1|{private}):3000$"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
