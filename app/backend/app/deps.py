"""공용 의존성. 테스트에서 app.dependency_overrides 로 바꿔 끼운다."""

from fastapi import Depends

from app.config import Settings, get_settings
from app.services.ollama_client import OllamaClient

_llm: OllamaClient | None = None


def get_llm(settings: Settings = Depends(get_settings)) -> OllamaClient:
    """프로세스 전체에서 클라이언트 하나 — 호출 직렬화 잠금(TD-06)을 공유하기 위해서다."""
    global _llm
    if _llm is None or _llm.settings is not settings:
        _llm = OllamaClient(settings)
    return _llm
