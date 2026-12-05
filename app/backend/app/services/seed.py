"""seed 적재 (TRD 6.3, D-02). 테이블이 비어 있을 때만 넣는다.

- ingredients.csv: 재료 사전. '#' 으로 시작하는 줄은 출처·라이선스 머리말
- recipes.json: seed 레시피. 필수 재료가 기본 양념뿐인 레시피는 넣지 않는다 (#2)
"""

import csv
import json
import logging
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Ingredient, Recipe, RecipeIngredient
from app.services.normalizer import Dictionary, clean, key

log = logging.getLogger(__name__)

MIN_STEPS, MAX_STEPS = 3, 15


def seed_dir(configured: str = "") -> Path | None:
    """설정값 → 컨테이너 마운트(/app/seed) → 저장소의 app/db/seed 순서로 찾는다"""
    here = Path(__file__).resolve()
    for p in [configured, "/app/seed", here.parents[3] / "db" / "seed" if len(here.parents) > 3 else ""]:
        if p and (Path(p) / "recipes.json").exists():
            return Path(p)
    return None


def read_ingredients(path: Path) -> list[dict]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    rows = []
    for r in csv.DictReader(lines):
        rows.append({
            "name": clean(r["name"]),
            "category": r["category"] or None,
            "aliases": [clean(a) for a in r["aliases"].split(";") if a.strip()],
            "is_basic_seasoning": r["is_basic_seasoning"].strip() == "1",
        })
    return rows


def read_recipes(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["recipes"]


def problems(recipe: dict, dictionary: Dictionary) -> list[str]:
    """seed 레시피 검사. 비어 있으면 통과"""
    out = []
    if not MIN_STEPS <= len(recipe["steps"]) <= MAX_STEPS:
        out.append(f"단계 수 {len(recipe['steps'])}")
    names = [i["name"] for i in recipe["ingredients"]]
    if len({key(n) for n in names}) != len(names):
        out.append("재료 이름 중복")
    unknown = [n for n in names if dictionary.lookup(n) is None]
    if unknown:
        out.append(f"사전에 없는 재료 {unknown}")
    required = [i for i in recipe["ingredients"] if not i.get("optional")]
    if not any(not dictionary.is_seasoning(i["name"]) for i in required):
        out.append("기본 양념이 아닌 필수 재료가 없음 (#2)")
    if recipe["difficulty"] not in ("쉬움", "보통", "어려움"):
        out.append(f"난이도 {recipe['difficulty']}")
    return out


def load(db: Session, directory: Path) -> dict[str, int]:
    """비어 있는 테이블만 채운다. 넣은 개수를 돌려준다."""
    added = {"ingredients": 0, "recipes": 0, "skipped": 0}
    if not db.scalar(select(func.count()).select_from(Ingredient)):
        for row in read_ingredients(directory / "ingredients.csv"):
            db.add(Ingredient(**row))
            added["ingredients"] += 1
        db.flush()

    if not db.scalar(select(func.count()).select_from(Recipe).where(Recipe.source == "seed")):
        dictionary = Dictionary(db)
        for r in read_recipes(directory / "recipes.json"):
            bad = problems(r, dictionary)
            if bad:
                log.warning("seed 레시피 '%s' 건너뜀: %s", r["title"], "; ".join(bad))
                added["skipped"] += 1
                continue
            recipe = Recipe(
                title=r["title"], description=r.get("description"), cook_time_min=r["cook_time_min"],
                difficulty=r["difficulty"], servings=r["servings"], steps=r["steps"], source="seed", reviewed=True,
            )
            for pos, i in enumerate(r["ingredients"]):
                recipe.ingredients.append(RecipeIngredient(
                    raw_name=clean(i["name"]), amount=i.get("amount", ""), is_optional=bool(i.get("optional")),
                    ingredient_id=dictionary.lookup(i["name"]), position=pos,
                ))
            db.add(recipe)
            added["recipes"] += 1
    db.commit()
    return added
