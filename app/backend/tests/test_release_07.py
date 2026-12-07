"""07 마감: D-05 사진 보관 기간, D-08 텍스트 모델 미리 불러오기."""

import asyncio
import os
import time
import uuid

import httpx

from app.config import Settings
from app.models import Analysis
from app.services.ollama_client import OllamaClient
from app.services.retention import DAY_SEC, purge_old_photos
from tests.test_analyze import upload

EGG_ONION = {"ingredients": [{"name": "egg", "quantity": "", "confidence": 0.9},
                             {"name": "green onion", "quantity": "", "confidence": 0.9}]}
SQUID = {"ingredients": [{"name": "squid", "quantity": "", "confidence": 0.9}]}


# ---------- D-08 ----------

def test_warmup_scheduled_when_db_candidates_few(client, llm, jpeg_bytes, seeded, settings):
    llm.push(SQUID)  # 오징어만 → DB 후보 0개 (06 노트 3절)
    assert upload(client, jpeg_bytes).status_code == 200
    assert llm.warmed == [(settings.text_model, settings.warmup_keep_alive)]


def test_warmup_skipped_when_db_has_three(client, llm, jpeg_bytes, seeded):
    llm.push(EGG_ONION)  # 계란·대파 → DB 결과 10개, 생성 안 함 (AC-07)
    assert upload(client, jpeg_bytes).status_code == 200
    assert llm.warmed == []


def test_warmup_can_be_turned_off(client, llm, jpeg_bytes, settings):
    settings.warmup_text_model = False
    llm.push(SQUID)
    assert upload(client, jpeg_bytes).status_code == 200
    assert llm.warmed == []


def warm_client(handler) -> OllamaClient:
    return OllamaClient(Settings(ollama_base_url="http://ollama.test"), transport=httpx.MockTransport(handler))


def test_warm_posts_generate_with_keep_alive():
    seen = []

    def handler(req):
        seen.append((req.url.path, req.content))
        return httpx.Response(200, json={"done": True})

    assert asyncio.run(warm_client(handler).warm("exaone3.5:7.8b", "5m")) is True
    path, body = seen[0]
    assert path == "/api/generate" and b'"keep_alive":"5m"' in body.replace(b" ", b"")


def test_warm_failure_is_swallowed():
    def handler(req):
        return httpx.Response(500, text="boom")

    assert asyncio.run(warm_client(handler).warm("m", "5m")) is False


def test_warm_skips_while_other_call_runs():
    async def scenario():
        c = warm_client(lambda req: httpx.Response(200, json={}))
        lock = c._lock()
        await lock.acquire()  # 인식·생성 호출이 진행 중인 상태
        try:
            return await c.warm("m", "5m")
        finally:
            lock.release()

    assert asyncio.run(scenario()) is False


# ---------- D-05 ----------

def test_purge_removes_only_old_photos_and_keeps_analysis(session_factory, tmp_path):
    old, new = tmp_path / "old.jpg", tmp_path / "new.jpg"
    old.write_bytes(b"x")
    new.write_bytes(b"x")
    now = time.time()
    os.utime(old, (now - 31 * DAY_SEC, now - 31 * DAY_SEC))
    os.utime(new, (now - 29 * DAY_SEC, now - 29 * DAY_SEC))
    with session_factory() as db:
        a_old = Analysis(id=uuid.uuid4(), image_path=str(old), status="completed")
        a_new = Analysis(id=uuid.uuid4(), image_path=str(new), status="completed")
        db.add_all([a_old, a_new])
        db.commit()
        assert purge_old_photos(db, str(tmp_path), 30, now=now) == 1
        db.refresh(a_old)
        db.refresh(a_new)
        assert a_old.image_path is None and a_old.status == "completed"  # 기록은 남는다
        assert a_new.image_path == str(new)
    assert not old.exists() and new.exists()


def test_purge_disabled_or_missing_folder(session_factory, tmp_path):
    f = tmp_path / "a.jpg"
    f.write_bytes(b"x")
    os.utime(f, (0, 0))
    with session_factory() as db:
        assert purge_old_photos(db, str(tmp_path), 0) == 0
        assert purge_old_photos(db, str(tmp_path / "none"), 30) == 0
    assert f.exists()


# ---------- 휴대폰 접속 (NFR-06): 사설 IP 의 3000 포트만 CORS 허용 ----------

def test_cors_allows_private_lan_only():
    import re

    rx = re.compile(Settings().cors_origin_regex)
    for ok in ["http://localhost:3000", "http://172.30.1.93:3000", "http://192.168.0.12:3000", "http://10.0.0.5:3000"]:
        assert rx.match(ok), ok
    for bad in ["http://8.8.8.8:3000", "http://172.32.0.1:3000", "http://192.168.0.12:8000", "https://evil.com",
                "http://192.168.0.12:3000.evil.com"]:
        assert not rx.match(bad), bad
    assert Settings(cors_allow_lan=False).cors_origin_regex is None


def test_cors_preflight_from_phone(client):
    res = client.options("/api/health", headers={"Origin": "http://192.168.0.12:3000",
                                                 "Access-Control-Request-Method": "GET"})
    assert res.headers.get("access-control-allow-origin") == "http://192.168.0.12:3000"
