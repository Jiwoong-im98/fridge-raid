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
    """재료 사전 조회. 요청마다 한 번 읽는다 (사전 크기가 작다고 가정, 06 에서 재검토)."""

    def __init__(self, db: Session):
        self.by_key: dict[str, int] = {}
        for ing in db.scalars(select(Ingredient)):
            self.by_key.setdefault(key(ing.name), ing.id)
            for alias in ing.aliases or []:
                self.by_key.setdefault(key(alias), ing.id)

    def lookup(self, name: str) -> int | None:
        return self.by_key.get(key(name))


def same_ingredient(a: str, b: str) -> bool:
    """두 재료 이름이 같은 재료인지. 사전이 비어 있는 04 단계에서는 공백 무시 + 포함 관계로 본다
    (예: "돼지고기"와 "돼지고기 목살"). 06 에서 사전 aliases 비교로 바꾼다."""
    ka, kb = key(a), key(b)
    if ka == kb:
        return True
    if min(len(ka), len(kb)) < 2:
        return False
    return ka in kb or kb in ka
