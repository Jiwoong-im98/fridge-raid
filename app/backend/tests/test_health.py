from fastapi.testclient import TestClient

from app.api.health import check_db, fetch_ollama_models
from app.config import Settings, get_settings
from app.main import app
from app.services.ollama_client import has_model


def _client(db="ok", models=None):
    app.dependency_overrides[check_db] = lambda: db
    app.dependency_overrides[fetch_ollama_models] = lambda: models
    app.dependency_overrides[get_settings] = lambda: Settings(vision_model="qwen2.5vl:3b", text_model="qwen2.5:7b")
    return TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_health_all_ok():
    res = _client(models=["qwen2.5vl:3b", "qwen2.5:7b-instruct-q4_K_M"]).get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"server": "ok", "db": "ok", "ollama": "ok", "models": {"vision": True, "text": False}}


def test_health_ollama_down_keeps_server_up():
    # AC-10: Ollama 가 꺼져 있어도 서버는 응답한다
    res = _client(db="ok", models=None).get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["ollama"] == "down"
    assert body["models"] == {"vision": False, "text": False}


def test_health_db_down():
    res = _client(db="down", models=[]).get("/api/health")
    assert res.json()["db"] == "down"


def test_has_model():
    installed = ["qwen2.5vl:3b", "qwen2.5:7b-instruct-q4_K_M"]
    assert has_model(installed, "qwen2.5vl:3b")
    assert has_model(installed, "qwen2.5")
    assert not has_model(installed, "qwen2.5:7b")
    assert not has_model(installed, "")
