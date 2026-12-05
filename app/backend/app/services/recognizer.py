"""AI-01 재료 인식 (PRD 5.2·5.5, TRD 7.2)."""

import base64
import logging
from dataclasses import dataclass

from pydantic import ValidationError

from app.config import Settings
from app.errors import AppError
from app.schemas.llm import DetectedIngredients
from app.services import prompts
from app.services.budget import Budget
from app.services.normalizer import Normalized, normalize_detected
from app.services.ollama_client import OllamaClient

log = logging.getLogger(__name__)
SCHEMA = DetectedIngredients.model_json_schema()
MAX_ATTEMPTS = 2  # 스키마 위반 시 같은 입력으로 1회 재시도


@dataclass
class Recognition:
    result: Normalized
    raw: list[dict]
    model_version: str
    prompt_version: str
    llm_ms: int
    attempts: int


async def recognize(llm: OllamaClient, settings: Settings, image_jpeg: bytes, budget: Budget) -> Recognition:
    prompt_version = settings.recognize_prompt
    prompt = prompts.load(prompt_version)
    image_b64 = base64.b64encode(image_jpeg).decode()
    options = {"temperature": 0, "num_ctx": settings.ollama_num_ctx, "num_predict": settings.recognize_num_predict}
    llm_ms = 0
    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            res = await llm.chat(model=settings.vision_model, prompt=prompt, schema=SCHEMA, budget=budget,
                                 options=options, images=[image_b64])
        except AppError as e:
            if e.code == "ERR-05" and attempt < MAX_ATTEMPTS:  # Ollama 가 5xx 를 준 경우도 1회 재시도
                last_error = e.detail
                continue
            raise
        llm_ms += res.wall_ms
        try:
            parsed = DetectedIngredients.model_validate_json(res.content)
        except ValidationError as e:
            # num_predict 상한에 걸려 JSON 이 잘린 경우도 여기로 온다
            last_error = str(e).splitlines()[0]
            log.warning("AI-01 스키마 위반 (시도 %d): %s", attempt, last_error)
            continue
        return Recognition(
            result=normalize_detected(parsed.ingredients),
            raw=[i.model_dump() for i in parsed.ingredients],
            model_version=settings.vision_model,
            prompt_version=prompt_version,
            llm_ms=llm_ms,
            attempts=attempt,
        )
    raise AppError("ERR-05", "recognize", detail=last_error)
