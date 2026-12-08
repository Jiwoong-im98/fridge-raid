"""AI-02 재료 정규화 (PRD 5.3, TRD 7.2 후처리, D-06).

- 인식 결과: 영어 이름 → 영한 대응표. 대응표에 없는 이름은 재료로 넣지 않고 `unregistered` 로 분리 (D-06)
- 이름 공백·중복 제거, confidence 0.5 미만은 low_confidence
- 재료 사전(ingredients 테이블)의 name·aliases 로 ingredient_id 를 붙인다. 사전은 06 에서 채운다
"""

import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ingredient
from app.schemas.llm import DetectedIngredient
from app.services.en_ko import to_korean

HANGUL = re.compile(r"[가-힣]")
LOW_CONFIDENCE = 0.5  # FR-ING-02


def clean(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip()


def key(name: str) -> str:
    """비교용 키: 공백 제거."""
    return re.sub(r"\s+", "", name)


@dataclass
class NormalizedIngredient:
    name: str
    quantity: str
    confidence: float
    low_confidence: bool
    ingredient_id: int | None = None
    source_name: str = ""  # 모델이 답한 원래 이름


@dataclass
class Normalized:
    ingredients: list[NormalizedIngredient] = field(default_factory=list)
    unregistered: list[str] = field(default_factory=list)


def normalize_detected(items: list[DetectedIngredient]) -> Normalized:
    out = Normalized()
    seen: dict[str, NormalizedIngredient] = {}
    seen_unregistered: set[str] = set()
    for item in items:
        raw = clean(item.name)
        if not raw:
            continue
        korean = raw if HANGUL.search(raw) else to_korean(raw)
        if korean is None:
            if raw.lower() not in seen_unregistered:
                seen_unregistered.add(raw.lower())
                out.unregistered.append(raw)
            continue
        k = key(korean)
        if k in seen:  # 중복은 합치고 더 높은 신뢰도를 남긴다
            prev = seen[k]
            if item.confidence > prev.confidence:
                prev.confidence = item.confidence
                prev.low_confidence = item.confidence < LOW_CONFIDENCE
            continue
        ni = NormalizedIngredient(
            name=korean,
            quantity=clean(item.quantity or ""),
            confidence=item.confidence,
            low_confidence=item.confidence < LOW_CONFIDENCE,
            source_name=raw,
        )
        seen[k] = ni
        out.ingredients.append(ni)
    return out


class Dictionary:
    """재료 사전(ingredients) 조회 (POL-MATCH-02, TRD 6.2). 요청마다 한 번 읽는다.
    사전 크기가 작아(seed 137개) 메모리에 올려 두고 비교한다."""

    def __init__(self, db: Session):
        self.by_key: dict[str, int] = {}
        self.names: dict[int, str] = {}
        self.seasoning_ids: set[int] = set()
        self.categories: dict[int, str | None] = {}
        for ing in db.scalars(select(Ingredient)):
            self.names[ing.id] = ing.name
            self.categories[ing.id] = ing.category
            if ing.is_basic_seasoning:
                self.seasoning_ids.add(ing.id)
            for n in [ing.name, *(ing.aliases or [])]:
                self.by_key.setdefault(key(n), ing.id)

    def lookup(self, name: str) -> int | None:
        return self.by_key.get(key(name))

    def canonical(self, name: str) -> str:
        """사전 대표 이름. 없으면 입력 그대로"""
        i = self.lookup(name)
        return self.names[i] if i is not None else clean(name)

    def category(self, name: str) -> str | None:
        i = self.lookup(name)
        return self.categories.get(i) if i is not None else None

    def is_seasoning(self, name: str, ingredient_id: int | None = None) -> bool:
        """기본 양념인지. 사전에 있으면 is_basic_seasoning, 없으면 기본 양념 목록과 이름 비교"""
        i = ingredient_id if ingredient_id is not None else self.lookup(name)
        if i is not None and i in self.names:
            return i in self.seasoning_ids
        from app.services.prompts import BASIC_SEASONINGS  # 순환 import 방지

        return any(same_ingredient(name, s) for s in BASIC_SEASONINGS)


def same_ingredient(a: str, b: str) -> bool:
    """사전에 없는 이름끼리 같은 재료인지 본다 (06). 한국어 합성어는 앞이 꾸미고 뒤가 중심이므로
    - 공백을 뺀 이름이 같거나
    - 한쪽이 다른 쪽의 뒷부분이거나 (표고버섯 ↔ 버섯, 맛소금 ↔ 소금)
    - 띄어 쓴 낱말 하나가 같으면 (돼지고기 목살 ↔ 돼지고기, 다진 마늘 ↔ 마늘)
    같은 재료로 본다. 앞부분만 같은 경우는 다른 재료다 (오이 ↔ 오이피클). 한 글자는 완전히 같을 때만."""
    ka, kb = key(a), key(b)
    if ka == kb:
        return True
    if min(len(ka), len(kb)) < 2:
        return False
    if ka.endswith(kb) or kb.endswith(ka):
        return True
    ta, tb = set(clean(a).split(" ")), set(clean(b).split(" "))
    short, long_ = (ta, tb) if len(ka) < len(kb) else (tb, ta)
    return len(long_) > 1 and key(" ".join(short)) in {key(t) for t in long_}
