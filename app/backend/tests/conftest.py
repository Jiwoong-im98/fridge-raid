"""테스트 공용 준비: SQLite DB, 가짜 Ollama 클라이언트, 임시 업로드 폴더."""

import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401 — 테이블 등록
from app.config import Settings, get_settings
from app.db import Base, get_db
from app.deps import get_llm
from app.errors import AppError
from app.main import app
from app.services.ollama_client import ChatResult


class FakeLlm:
    """미리 넣어 둔 응답을 차례로 돌려준다. 항목이 AppError 면 그 오류를 던진다."""

    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls: list[dict] = []
        self.warmed: list[tuple[str, str]] = []

    async def warm(self, model, keep_alive):
        self.warmed.append((model, keep_alive))
        return True

    def push(self, *items):
        self.responses.extend(items)

    async def chat(self, **kwargs):
        self.calls.append(kwargs)
        kwargs["budget"].require()
        item = self.responses.pop(0)
        if isinstance(item, AppError):
            raise item
        content = item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)
        return ChatResult(content=content, wall_ms=5, load_ms=0, eval_count=10)


@pytest.fixture
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def settings(tmp_path):
    return Settings(vision_model="qwen2.5vl:3b", text_model="exaone3.5:7.8b", upload_dir=str(tmp_path / "uploads"),
                    llm_timeout_sec=60)


@pytest.fixture
def llm():
    return FakeLlm()


@pytest.fixture
def client(session_factory, settings, llm):
    def _db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm] = lambda: llm
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_image(fmt="JPEG", size=(2000, 1500), color=(200, 30, 30)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def jpeg_bytes():
    return make_image()


def recipe(title="계란 볶음", ingredients=(("계란", "2개"), ("대파", "1대"), ("소금", "약간")), steps=4):
    return {
        "title": title,
        "ingredients": [{"name": n, "amount": a} for n, a in ingredients],
        "steps": [f"{i + 1}단계" for i in range(steps)],
        "cook_time_min": 15,
        "difficulty": "쉬움",
        "servings": 2,
    }


@pytest.fixture
def seeded(session_factory):
    """실제 seed 파일(app/db/seed)을 SQLite 에 넣는다. 레시피는 직접 작성한 50개만 (매칭 테스트가 그 결과에 기대므로).
    공공 데이터 변환분은 test_improvements_08 에서 따로 검사한다."""
    from app.services import seed

    with session_factory() as db:
        added = seed.load(db, seed.seed_dir(), public=False)
    return added
