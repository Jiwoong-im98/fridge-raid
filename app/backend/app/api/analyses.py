"""API-04 GET /api/analyses/{id} — 분석 상태·결과 (FR-COM-02)."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ERRORS, AppError
from app.models import Analysis
from app.schemas.api import AnalysisDetail
from app.services.matcher import Match
from app.services.recommender import to_out

router = APIRouter()


@router.get("/analyses/{analysis_id}", response_model=AnalysisDetail)
def analysis_detail(analysis_id: uuid.UUID, db: Session = Depends(get_db)) -> AnalysisDetail:
    a = db.get(Analysis, analysis_id)
    if a is None:
        raise AppError("NOT_FOUND", "analysis", message="분석 기록을 찾을 수 없어요")
    error = None
    if a.error_code:
        error = {"code": a.error_code, "message": ERRORS.get(a.error_code, (0, ""))[1], "step": a.failed_step}
    return AnalysisDetail(
        id=a.id, status=a.status, detected=a.detected_json, confirmed=a.confirmed_json, timings=a.timings or {},
        recommendations=[to_out(Match(r.recipe, float(r.match_rate), r.missing_ingredients), r.rank) for r in a.recommendations],
        error=error,
    )
