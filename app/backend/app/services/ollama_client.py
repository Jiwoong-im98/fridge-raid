"""Ollama HTTP 클라이언트. 02-setup 에서는 상태 확인만, 추론 호출은 04-backend-api 에서 추가한다."""

import httpx

from app.config import Settings


async def list_models(settings: Settings, timeout: float = 3.0) -> list[str]:
    """설치된 모델 이름 목록 (GET /api/tags). 연결 실패 시 httpx 예외를 그대로 올린다."""
    async with httpx.AsyncClient(base_url=settings.ollama_base_url, timeout=timeout) as client:
        res = await client.get("/api/tags")
        res.raise_for_status()
        return [m["name"] for m in res.json().get("models", [])]


def has_model(installed: list[str], wanted: str) -> bool:
    """'qwen2.5vl:3b' 처럼 태그까지 준 경우 정확히, 'qwen2.5vl' 처럼 이름만 준 경우 아무 태그나 일치."""
    if not wanted:
        return False
    if ":" in wanted:
        return wanted in installed
    return any(name.split(":")[0] == wanted for name in installed)
