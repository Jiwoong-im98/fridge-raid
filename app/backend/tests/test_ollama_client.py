"""Ollama 클라이언트: 전송 오류 → 오류 코드 (ERR-04·06·07), 시간 예산, 동시 1건 직렬화 (TD-06)."""

import asyncio

import httpx
import pytest

from app.config import Settings
from app.errors import AppError
from app.services.budget import Budget
from app.services.ollama_client import OllamaClient


def client_with(handler) -> OllamaClient:
    return OllamaClient(Settings(ollama_base_url="http://ollama.test"), transport=httpx.MockTransport(handler))


async def call(c: OllamaClient, budget_sec: float = 5):
    return await c.chat(model="m", prompt="p", schema={}, budget=Budget(budget_sec, "recognize"), options={})


def run(coro):
    return asyncio.run(coro)


def test_ok_returns_content():
    def handler(req):
        return httpx.Response(200, json={"message": {"content": '{"a":1}'}, "load_duration": 2_000_000, "eval_count": 3})

    res = run(call(client_with(handler)))
    assert res.content == '{"a":1}'
    assert res.load_ms == 2


def test_connection_refused_is_err04():
    def handler(req):
        raise httpx.ConnectError("refused", request=req)

    with pytest.raises(AppError) as e:
        run(call(client_with(handler)))
    assert e.value.code == "ERR-04" and e.value.status_code == 503 and e.value.step == "recognize"


def test_read_timeout_is_err06():
    def handler(req):
        raise httpx.ReadTimeout("slow", request=req)

    with pytest.raises(AppError) as e:
        run(call(client_with(handler)))
    assert e.value.code == "ERR-06" and e.value.status_code == 504


def test_budget_exhausted_before_call_is_err06():
    with pytest.raises(AppError) as e:
        run(call(client_with(lambda r: httpx.Response(200, json={})), budget_sec=0))
    assert e.value.code == "ERR-06"


def test_gpu_out_of_memory_is_err07():
    def handler(req):
        return httpx.Response(500, json={"error": "llama runner: CUDA error: out of memory"})

    with pytest.raises(AppError) as e:
        run(call(client_with(handler)))
    assert e.value.code == "ERR-07"


def test_model_not_installed_is_err04():
    def handler(req):
        return httpx.Response(404, json={"error": "model 'm' not found"})

    with pytest.raises(AppError) as e:
        run(call(client_with(handler)))
    assert e.value.code == "ERR-04" and "ollama pull" in e.value.message


def test_other_server_error_is_err05():
    with pytest.raises(AppError) as e:
        run(call(client_with(lambda r: httpx.Response(500, json={"error": "boom"}))))
    assert e.value.code == "ERR-05"


def test_calls_are_serialized():
    active = 0
    peak = 0

    async def handler(req):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.05)
        active -= 1
        return httpx.Response(200, json={"message": {"content": "{}"}})

    c = client_with(handler)

    async def main():
        await asyncio.gather(*(call(c) for _ in range(3)))

    run(main())
    assert peak == 1


def test_waiting_for_lock_counts_against_budget():
    async def handler(req):
        await asyncio.sleep(0.3)
        return httpx.Response(200, json={"message": {"content": "{}"}})

    c = client_with(handler)

    async def main():
        first = asyncio.create_task(call(c, budget_sec=5))
        await asyncio.sleep(0.01)
        with pytest.raises(AppError) as e:
            await call(c, budget_sec=1.1)  # 1초 이상 남아야 시작하는데, 대기 중에 예산이 끝난다
        await first
        return e.value

    err = run(main())
    assert err.code == "ERR-06"
