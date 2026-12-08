"""API-02 POST /api/recipes/recommend, API-03 GET /api/recipes/{id}."""

import logging
import time
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.analyze import mark_failed, ms
from app.config import Settings, get_settings
from app.db import get_db
from app.deps import get_llm
from app.errors import AppError
from app.models import Analysis, AnalysisStatus, Recipe, RecipeIngredient
from app.schemas.api import (
    CategoryCount, RecipeCard, RecipeDetail, RecipeIngredientOut, RecipeList, RecommendRequest, RecommendResponse,
)
from app.services import matcher, recommender
from app.services.budget import Budget
from app.services.generator import Generation, cooking_ingredients, generate, only_off_dish
from app.services.normalizer import Dictionary, clean, key
from app.services.ollama_client import OllamaClient

log = logging.getLogger(__name__)
router = APIRouter()
TARGET_COUNT = 3  # FR-REC-02, POL-GEN-01: DB 결과가 3개 미만이면 3 − n개만 생성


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

    # 1) DB 매칭 (POL-MATCH)
    t_db = time.perf_counter()
    dictionary = Dictionary(db)
    db_matches = matcher.find(db, dictionary, names, req.basic_seasoning_on,
                              min_rate=settings.min_match_rate, limit=settings.max_results)
    db_ms = ms(t_db)

    # 2) 부족분만 AI 생성 (POL-GEN-01). DB 결과가 3개 이상이면 LLM 을 부르지 않는다 (AC-07)
    need = max(0, TARGET_COUNT - len(db_matches))
    gen = Generation(requested=0, model_version=settings.text_model, prompt_version=settings.generate_prompt)
    generation_error = None
    pending = need > 0 and not req.generate
    if need == 0:
        log.info("analysis %s: DB 결과 %d개 → LLM 생성 생략 (POL-GEN-01)", analysis.id, len(db_matches))
    elif pending:
        log.info("analysis %s: DB 결과 %d개 먼저 반환, AI %d개 생성은 다음 요청으로 미룸 (08)", analysis.id, len(db_matches), need)
    else:
        log.info("analysis %s: DB 결과 %d개 → LLM %d개 생성 요청", analysis.id, len(db_matches), need)
        gen_names, left_out = cooking_ingredients(names, dictionary.category)
        if left_out:
            log.info("analysis %s: 생성에서 뺀 재료(과일·음료) %s (08)", analysis.id, left_out)
        try:
            gen = await generate(llm, settings, ingredients=gen_names, filters=req.filters, count=need,
                                 budget=Budget(settings.llm_timeout_sec, "recommend"),
                                 avoid_titles=[m.recipe.title for m in db_matches],
                                 fruit_only=only_off_dish(names, dictionary.category))
        except AppError as e:
            if not db_matches:
                analysis.timings = {**timings, "recommend_ms": ms(t0), "recommend_db_ms": db_ms}
                mark_failed(db, analysis, e, "recommend")
                raise
            # DB 결과가 있으면 그것만이라도 보여 준다
            log.warning("analysis %s: AI 생성 실패(%s), DB 결과 %d개만 반환", analysis.id, e.code, len(db_matches))
            generation_error = e.code

    if gen.filled:
        log.info("analysis %s: 단계에만 나온 재료를 목록에 채움 %s (08)", analysis.id, gen.filled)
    generated = recommender.save_generated(db, gen, dictionary)
    owned = matcher.Owned(dictionary, names, req.basic_seasoning_on)
    ranked = db_matches + recommender.score_generated(generated, owned)
    recs = recommender.replace_recommendations(db, analysis, ranked)
    analysis.status = AnalysisStatus.COMPLETED  # 0건이어도 추천완료 (ERR-08, decisions #3)
    elapsed = ms(t0)
    analysis.timings = {**timings, "recommend_ms": elapsed, "recommend_db_ms": db_ms, "recommend_db_count": len(db_matches),
                        "recommend_llm_ms": gen.llm_ms, "recommend_llm_calls": gen.calls}
    db.commit()

    return RecommendResponse(
        analysis_id=analysis.id, status=analysis.status, recommendations=recs, generated_count=len(generated),
        db_count=len(db_matches), shortfall=max(0, TARGET_COUNT - len(recs)), generation_error=generation_error,
        empty_reason=None if recs or pending else "no_match", elapsed_ms=elapsed, generation_pending=pending,
    )


@router.get("/recipes", response_model=RecipeList)
def list_recipes(
    category: str | None = None,
    q: str | None = Query(None, max_length=30),
    limit: int = Query(60, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> RecipeList:
    """API-08 레시피 둘러보기 (SCR-08). 저장된 레시피(seed + 검수된 AI)를 분류·검색으로 본다."""
    visible = or_(Recipe.source == "seed", Recipe.reviewed.is_(True))
    cat = func.coalesce(Recipe.category, "기타")
    counts = db.execute(select(cat, func.count()).where(visible).group_by(cat)).all()
    order = {"반찬": 0, "국&찌개": 1, "밥": 2, "일품": 3, "기타": 9}
    categories = sorted((CategoryCount(name=n, count=c) for n, c in counts), key=lambda x: (order.get(x.name, 5), x.name))

    cond = [visible]
    if category:
        cond.append(cat == category)
    if q and q.strip():
        like = f"%{q.strip()}%"
        cond.append(or_(Recipe.title.ilike(like),
                        Recipe.id.in_(select(RecipeIngredient.recipe_id).where(RecipeIngredient.raw_name.ilike(like)))))
    total = db.scalar(select(func.count()).select_from(Recipe).where(*cond)) or 0
    # 사진이 있는 레시피를 앞에, 그다음 id 순 (직접 작성 50개가 먼저)
    rows = db.scalars(select(Recipe).where(*cond)
                      .order_by(Recipe.image_url.is_(None), Recipe.id).offset(offset).limit(limit)).all()
    return RecipeList(total=total, categories=categories, items=[
        RecipeCard(id=r.id, title=r.title, category=r.category or "기타", cook_method=r.cook_method, image_url=r.image_url,
                   cook_time_min=r.cook_time_min, difficulty=r.difficulty, source=r.source) for r in rows
    ])


@router.get("/recipes/{recipe_id}", response_model=RecipeDetail)
def recipe_detail(recipe_id: int, analysis_id: uuid.UUID | None = None, db: Session = Depends(get_db)) -> RecipeDetail:
    recipe = db.get(Recipe, recipe_id)
    if recipe is None:
        raise AppError("NOT_FOUND", "recipe", message="레시피를 찾을 수 없어요")
    dictionary = Dictionary(db)
    owned: matcher.Owned | None = None
    if analysis_id is not None:
        analysis = db.get(Analysis, analysis_id)
        if analysis and analysis.confirmed_json:
            c = analysis.confirmed_json
            owned = matcher.Owned(dictionary, c.get("ingredients", []), c.get("basic_seasoning_on", True))
    return RecipeDetail(
        id=recipe.id, title=recipe.title, servings=recipe.servings, cook_time_min=recipe.cook_time_min,
        difficulty=recipe.difficulty, steps=recipe.steps, source=recipe.source, reviewed=recipe.reviewed,
        model_version=recipe.model_version, category=recipe.category, cook_method=recipe.cook_method,
        image_url=recipe.image_url, description=recipe.description,
        step_images=[(recipe.step_images or [])[k] if k < len(recipe.step_images or []) else "" for k in range(len(recipe.steps))],
        ingredients=[
            RecipeIngredientOut(
                name=i.raw_name, amount=i.amount, is_optional=i.is_optional,
                is_basic_seasoning=dictionary.is_seasoning(i.raw_name, i.ingredient_id),
                owned=None if owned is None else owned.has(i),
            )
            for i in recipe.ingredients
        ],
    )
