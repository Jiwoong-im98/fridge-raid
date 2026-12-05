"""API-05 GET /api/ingredients?q= — 재료 자동완성 (FR-ING-03). 이름·aliases 앞부분 일치."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Ingredient
from app.schemas.api import IngredientSuggestion

router = APIRouter()


@router.get("/ingredients", response_model=list[IngredientSuggestion])
def search_ingredients(
    q: str = Query(..., min_length=1, max_length=30), limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)
) -> list[IngredientSuggestion]:
    # 사전이 작다는 가정으로 파이썬에서 거른다 (SQLite 테스트와 같은 코드). 06 에서 aliases GIN 인덱스 쿼리로 바꾼다
    q = q.strip()
    name_hits, alias_hits = [], []
    for ing in db.scalars(select(Ingredient).order_by(Ingredient.name)):
        if ing.name.startswith(q):
            name_hits.append(ing)
        elif any(a.startswith(q) for a in ing.aliases or []):
            alias_hits.append(ing)
    return [IngredientSuggestion(id=i.id, name=i.name, category=i.category) for i in (name_hits + alias_hits)[:limit]]
