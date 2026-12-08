"""추천 조립: AI 생성 레시피 저장, 순위 저장 (POL-MATCH-03, POL-GEN-01~03).
DB 매칭은 matcher, 이 모듈은 저장과 응답 변환만 한다."""

from sqlalchemy.orm import Session

from app.models import Analysis, Recipe, RecipeIngredient, Recommendation
from app.schemas.api import RecommendationOut
from app.services.generator import Generation
from app.services.matcher import Match, Owned, score
from app.services.normalizer import Dictionary, key


def save_generated(db: Session, gen: Generation, dictionary: Dictionary) -> list[Recipe]:
    saved = []
    for g in gen.recipes:
        recipe = Recipe(
            title=g.title, cook_time_min=g.cook_time_min, difficulty=g.difficulty, servings=g.servings,
            steps=g.steps, source="ai", reviewed=False,  # POL-GEN-03, D-04: 검수 전에는 다시 추천하지 않는다
            model_version=gen.model_version, prompt_version=gen.prompt_version,
        )
        seen: set[str] = set()
        for pos, ing in enumerate(g.ingredients):
            name = ing.name.strip()[:50]
            if not name or key(name) in seen:  # PK(recipe_id, raw_name) 중복 방지
                continue
            seen.add(key(name))
            recipe.ingredients.append(RecipeIngredient(
                raw_name=name, amount=ing.amount.strip()[:50], ingredient_id=dictionary.lookup(name),
                is_optional=False, position=pos,
            ))
        db.add(recipe)
        saved.append(recipe)
    db.flush()  # id 받기
    return saved


def score_generated(recipes: list[Recipe], owned: Owned) -> list[Match]:
    """생성 레시피도 같은 방식으로 일치율을 계산한다. 필수 재료가 양념뿐이면 일치율 0 (생성기에서 이미 걸러진다)"""
    out = [score(r, owned) or Match(r, 0.0, []) for r in recipes]
    out.sort(key=lambda m: m.sort_key)
    return out


def replace_recommendations(db: Session, analysis: Analysis, ranked: list[Match]) -> list[RecommendationOut]:
    """ranked 순서대로 저장한다 (DB 결과 → 생성 결과, TRD 6.2). 같은 analysis 로 다시 추천하면 기존 추천을 지운다 (FR-REC-07)."""
    analysis.recommendations.clear()
    db.flush()
    out = []
    for rank, m in enumerate(ranked, start=1):
        analysis.recommendations.append(Recommendation(recipe_id=m.recipe.id, rank=rank, match_rate=m.rate,
                                                       missing_ingredients=m.missing))
        out.append(to_out(m, rank))
    return out


def to_out(m: Match, rank: int) -> RecommendationOut:
    r = m.recipe
    return RecommendationOut(
        recipe_id=r.id, title=r.title, match_rate=float(m.rate), cook_time_min=r.cook_time_min,
        difficulty=r.difficulty, servings=r.servings, missing=m.missing, source=r.source, rank=rank,
        image_url=r.image_url, category=r.category,
    )
