"""AI-03 레시피 생성 (PRD 5.2·5.5, TRD 7.3, decisions #1·#2·#7)."""

import logging
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.config import Settings
from app.errors import AppError
from app.schemas.api import Filters
from app.schemas.llm import GeneratedIngredient, GeneratedRecipe, GeneratedRecipes
from app.services import prompts
from app.services.budget import Budget
from app.services.normalizer import key, same_ingredient
from app.services.ollama_client import OllamaClient

log = logging.getLogger(__name__)
SCHEMA = GeneratedRecipes.model_json_schema()
MAX_CALLS = 2  # 첫 요청 + (스키마 위반 재시도 또는 부족분 재요청) 1회
MIN_STEPS, MAX_STEPS = 3, 15  # PRD 5.5: 2개 이하 또는 15개 초과는 비정상


@dataclass
class Generation:
    recipes: list[GeneratedRecipe] = field(default_factory=list)
    requested: int = 0
    calls: int = 0
    schema_failures: int = 0
    rejected: list[str] = field(default_factory=list)  # 버린 레시피와 이유 (로그·api-notes 용)
    filled: list[str] = field(default_factory=list)  # 단계에만 나와 재료 목록에 채운 이름 (08)
    llm_ms: int = 0
    model_version: str = ""
    prompt_version: str = ""

    @property
    def shortfall(self) -> int:
        return max(0, self.requested - len(self.recipes))


def describe_filters(f: Filters) -> str:
    parts = []
    if f.max_time:
        parts.append(f"조리 시간 {f.max_time}분 이내")
    if f.difficulty:
        parts.append(f"난이도 {f.difficulty}")
    if f.servings:
        parts.append(f"{f.servings}인분")
    return ", ".join(parts) if parts else "없음"


def is_seasoning(name: str) -> bool:
    return any(same_ingredient(name, s) for s in prompts.BASIC_SEASONINGS)


def reject_reason(recipe: GeneratedRecipe) -> str | None:
    if not MIN_STEPS <= len(recipe.steps) <= MAX_STEPS:
        return f"단계 수 {len(recipe.steps)}"
    if not any(not is_seasoning(i.name) for i in recipe.ingredients):
        return "기본 양념 외 재료 0개 (#2)"
    return None


# 반찬·요리에 억지로 들어가 어색한 레시피를 만드는 분류 (08, 07 검토: 바나나 간장 볶음 등)
OFF_DISH_CATEGORIES = {"과일", "음료"}
COOKING_FRUITS = {"레몬", "라임"}  # 양념처럼 쓰는 과일은 남긴다


def cooking_ingredients(names: list[str], category_of) -> tuple[list[str], list[str]]:
    """생성에 넘길 재료와 뺀 재료. 빼고 남는 게 없으면(과일만 있음 등) 원래 목록을 그대로 쓴다 (08)."""
    keep = [n for n in names if category_of(n) not in OFF_DISH_CATEGORIES or n in COOKING_FRUITS]
    if not keep:
        return list(names), []
    return keep, [n for n in names if n not in keep]


# 과일·음료만 있을 때 (08): 볶음·조림 양념을 주면 '바나나 간장 구이'처럼 억지 요리가 나온다.
# 이때만 양념을 줄이고 과일에 맞는 요리를 하라는 조건을 덧붙인다 (낱말을 베끼는 경향을 거꾸로 이용)
FRUIT_SEASONINGS = ["설탕", "소금", "식초", "물"]
FRUIT_ONLY_NOTE = "재료가 과일·음료뿐이다. 과일 샐러드·화채·디저트처럼 과일에 어울리는 간단한 요리만 만든다"


def conditions(filters: Filters, fruit_only: bool) -> str:
    base = describe_filters(filters)
    if not fruit_only:
        return base
    return FRUIT_ONLY_NOTE if base == "없음" else f"{base}; {FRUIT_ONLY_NOTE}"


def only_off_dish(names: list[str], category_of) -> bool:
    """확정 재료가 모두 과일(레몬·라임 제외)·음료인지"""
    return bool(names) and all(category_of(n) in OFF_DISH_CATEGORIES and n not in COOKING_FRUITS for n in names)


def fill_from_steps(recipe: GeneratedRecipe, available: list[str]) -> list[str]:
    """단계에는 나오는데 재료 목록에 없는 재료·기본 양념을 목록 끝에 채운다 (08).

    대상은 사용자 재료와 기본 양념뿐이다 (그 밖의 이름은 단계 문장에서 알아낼 수 없다).
    한 글자 이름(물·파 등)은 '국물'·'파프리카'처럼 다른 낱말 속에 흔히 들어 있어 건너뛴다.
    """
    text = " ".join(recipe.steps)
    added: list[str] = []
    candidates = [(n, "적당량") for n in available] + [(n, "약간") for n in prompts.BASIC_SEASONINGS]
    for name, amount in candidates:
        if len(name) < 2 or name not in text:
            continue
        if any(same_ingredient(i.name, name) for i in recipe.ingredients):
            continue
        recipe.ingredients.append(GeneratedIngredient(name=name, amount=amount))
        added.append(name)
    return added


async def generate(
    llm: OllamaClient, settings: Settings, *, ingredients: list[str], filters: Filters, count: int, budget: Budget,
    avoid_titles: list[str] = (), fruit_only: bool = False,
) -> Generation:
    gen = Generation(requested=count, model_version=settings.text_model, prompt_version=settings.generate_prompt)
    if count <= 0:
        return gen
    template = prompts.load(settings.generate_prompt)
    options = {"temperature": 0.7, "num_ctx": settings.ollama_num_ctx}
    titles: set[str] = {key(t) for t in avoid_titles}  # DB 결과와 같은 제목은 버린다

    while gen.shortfall and gen.calls < MAX_CALLS:
        need = gen.shortfall
        prompt = template.format(
            count=need,
            ingredients=", ".join(ingredients),
            seasonings=", ".join(FRUIT_SEASONINGS if fruit_only else prompts.BASIC_SEASONINGS),
            filters=conditions(filters, fruit_only),
        )
        gen.calls += 1
        try:
            res = await llm.chat(model=settings.text_model, prompt=prompt, schema=SCHEMA, budget=budget, options=options)
        except AppError as e:
            # 부족분 재요청이 시간 초과·실패하면 이미 받은 레시피만 돌려준다 (#1, #7)
            if gen.recipes and e.code in ("ERR-05", "ERR-06"):
                log.warning("AI-03 재요청 실패(%s), 받은 %d개만 반환", e.code, len(gen.recipes))
                break
            if e.code == "ERR-05" and gen.calls < MAX_CALLS:
                gen.schema_failures += 1
                continue
            raise
        gen.llm_ms += res.wall_ms
        try:
            parsed = GeneratedRecipes.model_validate_json(res.content)
        except ValidationError as e:
            gen.schema_failures += 1
            log.warning("AI-03 스키마 위반 (호출 %d): %s", gen.calls, str(e).splitlines()[0])
            continue
        for recipe in parsed.recipes:
            reason = reject_reason(recipe)
            if reason is None and key(recipe.title) in titles:
                reason = "같은 제목"
            if reason:
                gen.rejected.append(f"{recipe.title}: {reason}")
                continue
            if len(gen.recipes) < count:
                gen.filled += [f"{recipe.title}: {n}" for n in fill_from_steps(recipe, ingredients)]
                titles.add(key(recipe.title))
                gen.recipes.append(recipe)

    if not gen.recipes and gen.schema_failures == gen.calls:
        raise AppError("ERR-05", "recommend", detail=f"schema failures {gen.schema_failures}")
    return gen
