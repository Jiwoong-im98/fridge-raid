"""Ollama HTTP 클라이언트 (TRD 3.5, 7장).

- 추론 호출은 프로세스 전체에서 한 번에 하나만 보낸다 (TD-06). 대기 시간도 요청 예산에 포함된다
- 전송 오류를 오류 코드로 바꾼다: 연결 실패 ERR-04, 시간 초과 ERR-06, GPU 메모리 부족 ERR-07
- 응답 내용 검증·재시도는 호출하는 쪽(recognizer, generator)이 한다
"""

import asyncio
import logging
import time
from dataclasses import dataclass

import httpx

from app.config import Settings
from app.errors import AppError
from app.services.budget import Budget

log = logging.getLogger(__name__)

OOM_MARKERS = ("out of memory", "cuda error", "unable to allocate", "insufficient memory", "failed to allocate")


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


@dataclass
class ChatResult:
    content: str
    wall_ms: int
    load_ms: int
    eval_count: int | None


class OllamaClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.settings = settings
        self._transport = transport  # 테스트에서 MockTransport 를 넣는다
        self._locks: dict[int, asyncio.Lock] = {}

    def _lock(self) -> asyncio.Lock:
        # 이벤트 루프마다 잠금 하나 (테스트 클라이언트는 루프를 새로 만들 수 있다)
        loop_id = id(asyncio.get_running_loop())
        return self._locks.setdefault(loop_id, asyncio.Lock())

    async def chat(
        self,
        *,
        model: str,
        prompt: str,
        schema: dict,
        budget: Budget,
        options: dict,
        images: list[str] | None = None,
    ) -> ChatResult:
        message: dict = {"role": "user", "content": prompt}
        if images:
            message["images"] = images
        body = {
            "model": model,
            "messages": [message],
            "stream": False,
            "format": schema,
            "options": options,
            "keep_alive": self.settings.ollama_keep_alive,
        }
        lock = self._lock()
        wait = budget.require()  # 예산이 없으면 잠금을 기다리기 전에 ERR-06
        try:
            await asyncio.wait_for(lock.acquire(), timeout=wait)
        except TimeoutError as e:
            raise AppError("ERR-06", budget.step, detail="waiting for ollama lock") from e
        try:
            return await self._post(body, budget)
        finally:
            lock.release()

    async def warm(self, model: str, keep_alive: str, timeout: float = 120.0) -> bool:
        """모델만 메모리에 올린다 (D-08). 다른 호출이 진행 중이면 그걸 막지 않도록 건너뛴다.
        실패해도 오류를 올리지 않는다 — 미리 불러오기는 있으면 좋은 일이다."""
        lock = self._lock()
        if lock.locked():
            log.info("미리 불러오기 건너뜀: 다른 AI 호출 진행 중 (%s)", model)
            return False
        await lock.acquire()
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(
                base_url=self.settings.ollama_base_url, timeout=timeout, transport=self._transport
            ) as client:
                res = await client.post("/api/generate", json={"model": model, "keep_alive": keep_alive})
            res.raise_for_status()
            log.info("텍스트 모델 미리 불러오기 완료 %s (%.1f초, D-08)", model, time.perf_counter() - t0)
            return True
        except Exception as e:  # noqa: BLE001
            log.warning("텍스트 모델 미리 불러오기 실패 %s: %r", model, e)
            return False
        finally:
            lock.release()

    async def _post(self, body: dict, budget: Budget) -> ChatResult:
        timeout = budget.require()
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(
                base_url=self.settings.ollama_base_url, timeout=timeout, transport=self._transport
            ) as client:
                res = await client.post("/api/chat", json=body)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise AppError("ERR-04", budget.step, detail=repr(e)) from e
        except httpx.TimeoutException as e:
            raise AppError("ERR-06", budget.step, detail=repr(e)) from e
        except httpx.TransportError as e:
            raise AppError("ERR-04", budget.step, detail=repr(e)) from e

        if res.status_code >= 400:
            text = res.text.lower()
            if any(m in text for m in OOM_MARKERS):
                raise AppError("ERR-07", budget.step, detail=res.text[:300])
            if res.status_code == 404:  # 모델이 설치되지 않음
                raise AppError("ERR-04", budget.step, message="AI 모델이 설치되어 있지 않아요. ollama pull 로 받아 주세요",
                               detail=res.text[:300])
            raise AppError("ERR-05", budget.step, detail=f"ollama {res.status_code}: {res.text[:300]}")

        data = res.json()
        return ChatResult(
            content=data.get("message", {}).get("content", ""),
            wall_ms=int((time.perf_counter() - t0) * 1000),
            load_ms=int(data.get("load_duration", 0) / 1e6),
            eval_count=data.get("eval_count"),
        )
