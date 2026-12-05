"""추천 조립: 생성 레시피 저장, 일치율·부족 재료 계산, 정렬 (POL-MATCH-01·03, POL-GEN-02·03).
04 단계는 DB 매칭 없이 AI 생성만 쓴다. DB 매칭(후보 조회)은 06 에서 붙인다."""

from sqlalchemy.orm import Session

from app.models import Analysis, Recipe, RecipeIngredient, Recommendation
from app.schemas.api import RecommendationOut
from app.services import prompts
from app.services.generator import Generation, is_seasoning
from app.services.normalizer import Dictionary, key, same_ingredient


def owned_names(confirmed: list[str], seasoning_on: bool) -> list[str]:
    return confirmed + (prompts.BASIC_SEASONINGS if seasoning_on else [])


def score(ingredient_names: list[str], confirmed: list[str], seasoning_on: bool) -> tuple[float, list[str]]:
    """일치율 = 보유 필수 재료 ÷ 필수 재료. 기본 양념 토글이 켜져 있으면 양념은 계산에서 뺀다."""
    required = [n for n in ingredient_names if not (seasoning_on and is_seasoning(n))]
    if not required:
        return 0.0, []
    have = owned_names(confirmed, seasoning_on)
    missing = [n for n in required if not any(same_ingredient(n, h) for h in have)]
    return round((len(required) - len(missing)) / len(required), 3), missing


def save_generated(db: Session, gen: Generation) -> list[Recipe]:
    dictionary = Dictionary(db)
    saved = []
    for g in gen.recipes:
        recipe = Recipe(
            title=g.title, cook_time_min=g.cook_time_min, difficulty=g.difficulty, servings=g.servings,
            steps=g.steps, source="ai", reviewed=False,  # POL-GEN-03, D-04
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


def replace_recommendations(
    db: Session, analysis: Analysis, recipes: list[Recipe], confirmed: list[str], seasoning_on: bool
) -> list[RecommendationOut]:
    """같은 analysis 로 다시 추천하면 기존 추천을 지우고 새로 저장한다 (FR-REC-07)."""
    analysis.recommendations.clear()
    db.flush()
    scored = []
    for r in recipes:
        rate, missing = score([i.raw_name for i in r.ingredients], confirmed, seasoning_on)
        scored.append((r, rate, missing))
    # POL-MATCH-03: 일치율 ↓, 부족 재료 수 ↑, 조리 시간 ↑
    scored.sort(key=lambda x: (-x[1], len(x[2]), x[0].cook_time_min))
    out = []
    for rank, (r, rate, missing) in enumerate(scored, start=1):
        analysis.recommendations.append(Recommendation(recipe_id=r.id, rank=rank, match_rate=rate,
                                                       missing_ingredients=missing))
        out.append(to_out(r, rank, rate, missing))
    return out


def to_out(r: Recipe, rank: int, rate: float, missing: list[str]) -> RecommendationOut:
    return RecommendationOut(
        recipe_id=r.id, title=r.title, match_rate=float(rate), cook_time_min=r.cook_time_min,
        difficulty=r.difficulty, servings=r.servings, missing=missing, source=r.source, rank=rank,
    )
