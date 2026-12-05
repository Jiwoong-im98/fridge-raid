"""API-01 POST /api/analyze — 사진 → 재료 (FR-UPL, FR-ING-01·02·05, AI-01·02)."""

import logging
import time
import uuid
from dataclasses import asdict

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.deps import get_llm
from app.errors import AppError
from app.models import Analysis, AnalysisStatus
from app.schemas.api import AnalyzeResponse, IngredientOut
from app.services import image as image_svc
from app.services.budget import Budget
from app.services.normalizer import Dictionary
from app.services.ollama_client import OllamaClient
from app.services.recognizer import recognize

log = logging.getLogger(__name__)
router = APIRouter()


def ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def mark_failed(db: Session, analysis: Analysis, err: AppError, step: str) -> None:
    """ERR-08 을 뺀 모든 오류: status=오류, error_code, failed_step 기록 (TRD 10)."""
    analysis.status = AnalysisStatus.FAILED
    analysis.error_code = err.code
    analysis.failed_step = step
    db.commit()
    err.analysis_id = str(analysis.id)
    log.warning("analysis %s 실패 step=%s %s", analysis.id, step, err)


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    image: UploadFile = File(..., description="JPG·PNG·WEBP, 10MB 이하"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    llm: OllamaClient = Depends(get_llm),
) -> AnalyzeResponse:
    t0 = time.perf_counter()
    data = await image.read(settings.max_upload_mb * 1024 * 1024 + 1)  # 한도 + 1바이트까지만 읽는다
    image_svc.validate(data, image.content_type, settings.max_upload_mb)
    jpeg = image_svc.resize_to_jpeg(data)

    analysis = Analysis(id=uuid.uuid4(), status=AnalysisStatus.UPLOADED)
    analysis.image_path = image_svc.save(jpeg, settings.upload_dir, str(analysis.id))
    timings = {"upload_ms": ms(t0)}
    analysis.status = AnalysisStatus.RECOGNIZING
    analysis.timings = timings
    db.add(analysis)
    db.commit()

    t1 = time.perf_counter()
    try:
        rec = await recognize(llm, settings, jpeg, Budget(settings.llm_timeout_sec, "recognize"))
    except AppError as e:
        analysis.timings = {**timings, "recognize_ms": ms(t1)}
        mark_failed(db, analysis, e, "recognize")
        raise

    dictionary = Dictionary(db)
    for ing in rec.result.ingredients:
        ing.ingredient_id = dictionary.lookup(ing.name)
    items = [IngredientOut(name=i.name, ingredient_id=i.ingredient_id, quantity=i.quantity,
                           confidence=i.confidence, low_confidence=i.low_confidence) for i in rec.result.ingredients]

    analysis.detected_json = {
        "ingredients": [asdict(i) for i in rec.result.ingredients],
        "unregistered": rec.result.unregistered,
        "raw": rec.raw,
        "attempts": rec.attempts,
    }
    analysis.model_version = rec.model_version
    analysis.prompt_version = rec.prompt_version
    analysis.status = AnalysisStatus.AWAITING_CONFIRMATION  # 0개여도 확인대기 (FR-ING-05)
    elapsed = ms(t0)
    analysis.timings = {**timings, "recognize_ms": ms(t1), "llm_ms": rec.llm_ms, "total_ms": elapsed}
    db.commit()

    return AnalyzeResponse(
        analysis_id=analysis.id, status=analysis.status, ingredients=items, unregistered=rec.result.unregistered,
        model_version=rec.model_version, prompt_version=rec.prompt_version, elapsed_ms=elapsed,
    )
