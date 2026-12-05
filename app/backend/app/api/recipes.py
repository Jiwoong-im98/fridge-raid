"""API-02 POST /api/recipes/recommend, API-03 GET /api/recipes/{id}."""

import time
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.analyze import mark_failed, ms
from app.config import Settings, get_settings
from app.db import get_db
from app.deps import get_llm
from app.errors import AppError
from app.models import Analysis, AnalysisStatus, Recipe
from app.schemas.api import RecipeDetail, RecipeIngredientOut, RecommendRequest, RecommendResponse
from app.services import recommender
from app.services.budget import Budget
from app.services.generator import generate, is_seasoning
from app.services.normalizer import clean, key, same_ingredient
from app.services.ollama_client import OllamaClient

router = APIRouter()
TARGET_COUNT = 3  # FR-REC-02: DB 결과가 3개 미만이면 부족분 생성. 04 는 DB 매칭이 없어 늘 3개 생성


def confirmed_names(raw: list[str]) -> list[str]:
    names, seen = [], set()
    for n in raw:
        c = clean(n)
        if c and key(c) not in seen:
            seen.add(key(c))
            names.append(c)
    return names


@router.post("/recipes/recommend", response_model=RecommendResponse)
async def recommend(
    req: RecommendRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    llm: OllamaClient = Depends(get_llm),
) -> RecommendResponse:
    t0 = time.perf_counter()
    names = confirmed_names(req.ingredients)
    if not names:
        raise AppError("ERR-03", "recommend")  # TRD 5.1, AC-05
    if any(len(n) > 30 for n in names):
        raise AppError("ERR-03", "recommend", message="재료 이름은 30자 이하로 넣어 주세요")
    analysis = db.get(Analysis, req.analysis_id)
    if analysis is None:
        raise AppError("NOT_FOUND", "recommend", message="분석 기록을 찾을 수 없어요. 사진을 다시 올려 주세요")
    if not settings.text_model:
        raise AppError("ERR-04", "recommend", message="레시피 생성 모델(TEXT_MODEL)이 설정되지 않았어요")

    analysis.status = AnalysisStatus.RECOMMENDING
    analysis.basic_seasoning_on = req.basic_seasoning_on
    analysis.confirmed_json = {"ingredients": names, "basic_seasoning_on": req.basic_seasoning_on,
                               "filters": req.filters.model_dump()}
    analysis.error_code = analysis.failed_step = None
    timings = {k: v for k, v in (analysis.timings or {}).items() if not k.startswith("recommend")}
    db.commit()

    try:
        gen = await generate(llm, settings, ingredients=names, filters=req.filters, count=TARGET_COUNT,
                             budget=Budget(settings.llm_timeout_sec, "recommend"))
    except AppError as e:
        analysis.timings = {**timings, "recommend_ms": ms(t0)}
        mark_failed(db, analysis, e, "recommend")
        raise

    recipes = recommender.save_generated(db, gen)
    recs = recommender.replace_recommendations(db, analysis, recipes, names, req.basic_seasoning_on)
    analysis.status = AnalysisStatus.COMPLETED  # 0건이어도 추천완료 (ERR-08, decisions #3)
    elapsed = ms(t0)
    analysis.timings = {**timings, "recommend_ms": elapsed, "recommend_llm_ms": gen.llm_ms,
                        "recommend_llm_calls": gen.calls}
    db.commit()

    return RecommendResponse(
        analysis_id=analysis.id, status=analysis.status, recommendations=recs, generated_count=len(recipes),
        shortfall=gen.shortfall, empty_reason=None if recs else "no_match", elapsed_ms=elapsed,
    )


@router.get("/recipes/{recipe_id}", response_model=RecipeDetail)
def recipe_detail(recipe_id: int, analysis_id: uuid.UUID | None = None, db: Session = Depends(get_db)) -> RecipeDetail:
    recipe = db.get(Recipe, recipe_id)
    if recipe is None:
        raise AppError("NOT_FOUND", "recipe", message="레시피를 찾을 수 없어요")
    have: list[str] | None = None
    if analysis_id is not None:
        analysis = db.get(Analysis, analysis_id)
        if analysis and analysis.confirmed_json:
            c = analysis.confirmed_json
            have = recommender.owned_names(c.get("ingredients", []), c.get("basic_seasoning_on", True))
    return RecipeDetail(
        id=recipe.id, title=recipe.title, servings=recipe.servings, cook_time_min=recipe.cook_time_min,
        difficulty=recipe.difficulty, steps=recipe.steps, source=recipe.source, reviewed=recipe.reviewed,
        model_version=recipe.model_version,
        ingredients=[
            RecipeIngredientOut(
                name=i.raw_name, amount=i.amount, is_optional=i.is_optional, is_basic_seasoning=is_seasoning(i.raw_name),
                owned=None if have is None else any(same_ingredient(i.raw_name, h) for h in have),
            )
            for i in recipe.ingredients
        ],
    )
