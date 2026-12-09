"""DB 레시피 일치율 매칭 (POL-MATCH-01~05, TRD 6.2).

- 확정 재료 이름을 사전(name·aliases)으로 재료 ID 로 바꾼다. 사전에 없는 이름은 이름 규칙(same_ingredient)으로 비교한다
- 기본 양념 토글이 켜져 있으면 기본 양념은 필수 재료에서 뺀다 (보유로 본다)
- 일치율 = 보유 필수 재료 ÷ 필수 재료. 필수 재료가 0개면 후보에서 뺀다 (#2)
- 표시 기준(D-03) 이상만, 일치율 ↓ → 부족 재료 수 ↑ → 조리 시간 ↑, 최대 10개
- 일치율이 기준과 같으면 주재료(처음 나오는 양념 아닌 필수 재료)가 있어야 한다 (POL-MATCH-06, 08)
"""

from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Recipe, RecipeIngredient
from app.services.normalizer import Dictionary, same_ingredient


@dataclass
class Match:
    recipe: Recipe
    rate: float
    missing: list[str]

    @property
    def sort_key(self):  # POL-MATCH-03
        return (-self.rate, len(self.missing), self.recipe.cook_time_min, self.recipe.id or 0)


class Owned:
    """사용자가 가진 재료. 사전 ID 와 이름을 함께 들고 비교한다."""

    def __init__(self, dictionary: Dictionary, confirmed: list[str], seasoning_on: bool):
        self.dic = dictionary
        self.seasoning_on = seasoning_on
        self.ids = {i for i in (dictionary.lookup(n) for n in confirmed) if i is not None}
        # 사전 대표 이름도 함께 둔다 (달걀 → 계란)
        self.names = list(dict.fromkeys([*confirmed, *(dictionary.names[i] for i in self.ids)]))

    def is_free_seasoning(self, ri: RecipeIngredient) -> bool:
        """토글이 켜져 있어 보유로 치는 기본 양념인지"""
        return self.seasoning_on and self.dic.is_seasoning(ri.raw_name, ri.ingredient_id)

    def has(self, ri: RecipeIngredient) -> bool:
        if self.is_free_seasoning(ri):
            return True
        rid = ri.ingredient_id if ri.ingredient_id is not None else self.dic.lookup(ri.raw_name)
        if rid is not None and rid in self.ids:
            return True
        names = [ri.raw_name] + ([self.dic.names[rid]] if rid is not None and rid in self.dic.names else [])
        return any(same_ingredient(n, h) for n in names for h in self.names)


def score(recipe: Recipe, owned: Owned) -> Match | None:
    """일치율·부족 재료. 필수 재료가 없으면 None (#2)"""
    required = [ri for ri in recipe.ingredients if not ri.is_optional and not owned.is_free_seasoning(ri)]
    if not required:
        return None
    missing = [ri.raw_name for ri in required if not owned.has(ri)]
    return Match(recipe, round((len(required) - len(missing)) / len(required), 3), missing)


def candidates(db: Session) -> list[Recipe]:
    """seed 와 검수된 AI 레시피 (D-04: 검수되지 않은 AI 레시피는 재사용하지 않는다).
    레시피 수가 작아(08 기준 1,042개) 모두 읽어 계산한다. 수천 개가 되면 TRD 6.2 의 SQL 후보 조회로 좁힌다."""
    stmt = (
        select(Recipe)
        .where(or_(Recipe.source == "seed", Recipe.reviewed.is_(True)))
        .options(selectinload(Recipe.ingredients))
    )
    return list(db.scalars(stmt))


def main_ingredient(recipe: Recipe, dic: Dictionary) -> RecipeIngredient | None:
    """주재료: 재료 목록에서 처음 나오는 필수 재료 중 양념이 아닌 것 (POL-MATCH-06)"""
    for ri in recipe.ingredients:
        if not ri.is_optional and not dic.is_seasoning(ri.raw_name, ri.ingredient_id):
            return ri
    return None


def keeps(m: Match, owned: Owned, min_rate: float) -> bool:
    """표시 기준 통과 여부 (POL-MATCH-04 + POL-MATCH-06, 08).
    주재료가 없으면 기준에 '걸친' 결과(일치율 = 기준)는 뺀다. 필수 재료 2개 중 곁재료(우유 등)
    하나만 있어도 50%가 되어 '장어찜' 같은 결과가 나오던 문제. 첫 재료가 늘 주재료는 아니라서
    (계란볶음밥의 밥) 기준을 넘는 결과는 그대로 둔다."""
    if m.rate < min_rate:
        return False
    if m.rate > min_rate:
        return True
    main = main_ingredient(m.recipe, owned.dic)
    return main is None or owned.has(main)


def find(
    db: Session, dictionary: Dictionary, confirmed: list[str], seasoning_on: bool, *, min_rate: float, limit: int
) -> list[Match]:
    owned = Owned(dictionary, confirmed, seasoning_on)
    matches = [m for r in candidates(db) if (m := score(r, owned)) is not None and keeps(m, owned, min_rate)]
    matches.sort(key=lambda m: m.sort_key)
    return matches[:limit]
