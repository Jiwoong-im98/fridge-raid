"""오류 코드 (TRD 10). 응답 형식: {"error": {"code", "message", "step"}}."""

from fastapi import Request
from fastapi.responses import JSONResponse

# code: (HTTP 상태, 기본 안내 문구)
ERRORS: dict[str, tuple[int, str]] = {
    "ERR-01": (413, "10MB 이하 사진을 올려 주세요"),
    "ERR-02": (415, "JPG·PNG·WEBP만 올릴 수 있어요"),
    "ERR-03": (400, "재료를 하나 이상 넣어 주세요"),
    "ERR-04": (503, "AI 서버에 연결할 수 없어요. Ollama가 실행 중인지 확인해 주세요"),
    "ERR-05": (502, "AI 응답을 처리하지 못했어요. 다시 시도해 주세요"),
    "ERR-06": (504, "시간이 너무 오래 걸려요. 다시 시도해 주세요"),
    "ERR-07": (503, "AI 모델을 올리지 못했어요. 다른 GPU 앱을 종료한 뒤 다시 시도해 주세요"),
    # ERR 목록 밖: 없는 id 조회 (문서 ID 를 새로 만들지 않고 일반 코드로 둔다)
    "NOT_FOUND": (404, "요청한 항목을 찾을 수 없어요"),
}
STEP_MESSAGES = {
    ("ERR-05", "recognize"): "재료 인식에 실패했어요. 다시 시도해 주세요",
    ("ERR-05", "recommend"): "레시피 추천에 실패했어요. 다시 시도해 주세요",
}


class AppError(Exception):
    def __init__(self, code: str, step: str | None = None, message: str | None = None, detail: str = ""):
        self.code = code
        self.step = step
        self.status_code, default = ERRORS.get(code, (500, "알 수 없는 오류가 발생했어요"))
        self.message = message or STEP_MESSAGES.get((code, step), default)
        self.detail = detail  # 로그용. 응답에는 넣지 않는다
        self.analysis_id: str | None = None
        super().__init__(f"{code} {step or ''} {detail}".strip())


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    body: dict = {"code": exc.code, "message": exc.message, "step": exc.step}
    if exc.analysis_id:
        body["analysis_id"] = exc.analysis_id  # 다시 시도할 때 쓰도록 (FR-COM-02)
    return JSONResponse(status_code=exc.status_code, content={"error": body})
