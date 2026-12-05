"""API-01 사진 → 재료. AC-02(형식·용량), 재시도, 오류 상태 기록, D-06 후처리."""

from PIL import Image

from app.errors import AppError
from app.models import Analysis
from tests.conftest import make_image

DETECTED = {"ingredients": [
    {"name": "egg", "quantity": "6", "confidence": 0.9},
    {"name": "green onion", "quantity": "", "confidence": 0.4},
    {"name": "eggs", "quantity": "", "confidence": 0.95},  # 중복 → 합침
    {"name": "tropicana", "quantity": "", "confidence": 0.8},  # 대응표 밖 → unregistered
    {"name": "canned", "quantity": "", "confidence": 0.8},
    {"name": "canned", "quantity": "", "confidence": 0.8},
]}


def upload(client, data, name="a.jpg", ctype="image/jpeg"):
    return client.post("/api/analyze", files={"image": (name, data, ctype)})


def test_analyze_ok(client, llm, jpeg_bytes, session_factory, settings):
    llm.push(DETECTED)
    res = upload(client, jpeg_bytes)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "awaiting_confirmation"
    assert [i["name"] for i in body["ingredients"]] == ["계란", "대파"]
    egg, onion = body["ingredients"]
    assert egg["confidence"] == 0.95 and not egg["low_confidence"]
    assert onion["low_confidence"]  # FR-ING-02
    assert body["unregistered"] == ["tropicana", "canned"]
    assert body["model_version"] == "qwen2.5vl:3b" and body["prompt_version"] == "recognize_v3"

    # 비전 모델 호출 옵션: 이미지 1장, 출력 토큰 상한 (D-06 반복 루프 차단)
    call = llm.calls[0]
    assert call["model"] == "qwen2.5vl:3b" and len(call["images"]) == 1
    assert call["options"]["num_predict"] == settings.recognize_num_predict

    with session_factory() as db:
        a = db.get(Analysis, __import__("uuid").UUID(body["analysis_id"]))
        assert a.status == "awaiting_confirmation"
        assert {"upload_ms", "recognize_ms", "total_ms"} <= set(a.timings)
        saved = Image.open(a.image_path)
        assert max(saved.size) == 1280  # FR-UPL-04: 2000x1500 → 1280x960


def test_analyze_zero_ingredients_still_awaits_confirmation(client, llm, jpeg_bytes):
    llm.push({"ingredients": []})
    res = upload(client, jpeg_bytes)
    assert res.status_code == 200
    assert res.json()["ingredients"] == [] and res.json()["status"] == "awaiting_confirmation"  # FR-ING-05


def test_png_and_webp_accepted(client, llm):
    llm.push({"ingredients": []}, {"ingredients": []})
    assert upload(client, make_image("PNG"), "a.png", "image/png").status_code == 200
    assert upload(client, make_image("WEBP"), "a.webp", "image/webp").status_code == 200


def test_schema_violation_retries_once(client, llm, jpeg_bytes):
    llm.push("not json", DETECTED)
    res = upload(client, jpeg_bytes)
    assert res.status_code == 200
    assert len(llm.calls) == 2


def test_schema_violation_twice_is_err05_and_recorded(client, llm, jpeg_bytes, session_factory):
    llm.push("not json", '{"ingredients": [{"name": "x"}]}')
    res = upload(client, jpeg_bytes)
    assert res.status_code == 502
    err = res.json()["error"]
    assert err["code"] == "ERR-05" and err["step"] == "recognize"
    with session_factory() as db:
        a = db.get(Analysis, __import__("uuid").UUID(err["analysis_id"]))
        assert (a.status, a.error_code, a.failed_step) == ("failed", "ERR-05", "recognize")


# AC-02: 허용 밖 형식이나 10MB 초과 사진은 업로드되지 않고 이유가 표시된다
def test_ac02_too_large_is_err01(client, llm, session_factory):
    big = b"\xff\xd8\xff" + b"0" * (10 * 1024 * 1024)
    res = upload(client, big)
    assert res.status_code == 413
    assert res.json()["error"] == {"code": "ERR-01", "message": "10MB 이하 사진을 올려 주세요", "step": "upload"}
    assert llm.calls == []
    with session_factory() as db:
        assert db.query(Analysis).count() == 0


def test_ac02_wrong_format_is_err02(client, llm):
    gif = make_image("GIF")
    res = upload(client, gif, "a.gif", "image/gif")
    assert res.status_code == 415 and res.json()["error"]["code"] == "ERR-02"


def test_ac02_disguised_file_is_err02(client, llm):
    # 확장자·Content-Type 은 JPEG 인데 내용은 텍스트 (매직 바이트 검사)
    res = upload(client, b"hello, this is not an image", "a.jpg", "image/jpeg")
    assert res.status_code == 415 and res.json()["error"]["code"] == "ERR-02"
    assert llm.calls == []


def test_ac02_truncated_jpeg_is_err02(client, llm, jpeg_bytes):
    res = upload(client, jpeg_bytes[:200])
    assert res.status_code == 415


# AC-10: Ollama 를 끄고 요청하면 연결 오류 안내가 나오고 서버는 멈추지 않는다
def test_ac10_ollama_down_then_server_keeps_running(client, llm, jpeg_bytes):
    llm.push(AppError("ERR-04", "recognize"))
    res = upload(client, jpeg_bytes)
    assert res.status_code == 503
    err = res.json()["error"]
    assert err["code"] == "ERR-04" and "Ollama" in err["message"]
    llm.push(DETECTED)
    assert upload(client, jpeg_bytes).status_code == 200


def test_timeout_is_err06(client, llm, jpeg_bytes):
    llm.push(AppError("ERR-06", "recognize"))
    res = upload(client, jpeg_bytes)
    assert res.status_code == 504 and res.json()["error"]["code"] == "ERR-06"
