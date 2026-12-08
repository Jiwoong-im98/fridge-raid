"""seed 적재 (TRD 6.3, D-02). 서버를 켤 때마다 DB에 없는 재료·레시피만 더한다 (08부터).

- ingredients.csv: 재료 사전. '#' 으로 시작하는 줄은 출처·라이선스 머리말
- recipes.json: 직접 작성한 seed 레시피. recipes_*.json: 공공 데이터 변환분 (08, 식품안전나라)
- 필수 재료가 기본 양념뿐인 레시피는 넣지 않는다 (#2). 같은 제목의 seed 레시피가 있으면 건너뛴다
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


def recipe_files(directory: Path, public: bool = True) -> list[Path]:
    """직접 작성분을 먼저 읽어 같은 제목이면 직접 작성분이 남게 한다. public=False 면 직접 작성분만"""
    return [directory / "recipes.json", *(sorted(directory.glob("recipes_*.json")) if public else [])]


def problems(recipe: dict, dictionary: Dictionary) -> list[str]:
    """seed 레시피 검사. 비어 있으면 통과"""
    out = []
    if not MIN_STEPS <= len(recipe["steps"]) <= MAX_STEPS:
        out.append(f"단계 수 {len(recipe['steps'])}")
    names = [i["name"] for i in recipe["ingredients"]]
    if len({key(n) for n in names}) != len(names):
        out.append("재료 이름 중복")
    # 사전에 없는 재료도 받는다 (공공 데이터의 드문 재료, 08). 매칭은 이름 규칙으로 비교한다.
    # 직접 작성 seed 는 전부 사전에 있어야 한다 (tests/test_seed.py 가 검사)
    required = [i for i in recipe["ingredients"] if not i.get("optional")]
    if not any(not dictionary.is_seasoning(i["name"]) for i in required):
        out.append("기본 양념이 아닌 필수 재료가 없음 (#2)")
    if recipe["difficulty"] not in ("쉬움", "보통", "어려움"):
        out.append(f"난이도 {recipe['difficulty']}")
    return out


def guess_category(title: str) -> str:
    """직접 작성 레시피의 분류 (공공 데이터 분류에 맞춤, 08)"""
    if any(w in title for w in ("국", "찌개", "탕")):
        return "국&찌개"
    if any(w in title for w in ("밥", "죽")):
        return "밥"
    if any(w in title for w in ("국수", "면", "떡볶이", "라면", "파스타")):
        return "일품"
    return "반찬"


def extra_fields(r: dict) -> dict:
    return {"category": r.get("category") or guess_category(r["title"]), "cook_method": r.get("cook_method"),
            "image_url": r.get("image_url"), "step_images": r.get("step_images")}


def ingredient_rows(r: dict, dictionary: Dictionary) -> list[RecipeIngredient]:
    return [RecipeIngredient(raw_name=clean(i["name"]), amount=i.get("amount", ""), is_optional=bool(i.get("optional")),
                             ingredient_id=dictionary.lookup(i["name"]), position=pos)
            for pos, i in enumerate(r["ingredients"])]


def sync(old: Recipe, r: dict, dictionary: Dictionary) -> bool:
    """seed 파일이 기준이다. 이미 들어간 레시피의 내용이 파일과 다르면 맞춘다 (id 는 그대로, 08).
    바뀐 것이 있으면 True"""
    fields = {"description": r.get("description"), "cook_time_min": r["cook_time_min"], "difficulty": r["difficulty"],
              "servings": r["servings"], "steps": r["steps"], **extra_fields(r)}
    changed = False
    for k, v in fields.items():
        if getattr(old, k) != v:
            setattr(old, k, v)
            changed = True
    want = [(clean(i["name"]), i.get("amount", ""), bool(i.get("optional"))) for i in r["ingredients"]]
    have = [(i.raw_name, i.amount, i.is_optional) for i in old.ingredients]
    if want != have:
        old.ingredients.clear()
        db = Session.object_session(old)
        db.flush()  # (recipe_id, raw_name) 기본키가 겹치지 않게 지운 것을 먼저 반영
        old.ingredients.extend(ingredient_rows(r, dictionary))
        changed = True
    return changed


def load(db: Session, directory: Path, public: bool = True) -> dict[str, int]:
    """DB에 없는 재료·레시피만 더한다. 더한 개수를 돌려준다."""
    added = {"ingredients": 0, "recipes": 0, "skipped": 0}
    known = {key(n) for n in db.scalars(select(Ingredient.name))}
    for row in read_ingredients(directory / "ingredients.csv"):
        if key(row["name"]) not in known:
            known.add(key(row["name"]))
            db.add(Ingredient(**row))
            added["ingredients"] += 1
    db.flush()

    dictionary = Dictionary(db)
    existing = {key(x.title): x for x in db.scalars(select(Recipe).where(Recipe.source == "seed"))}
    titles = set(existing)
    for path in recipe_files(directory, public):
        if not path.exists():
            continue
        for r in read_recipes(path):
            if key(r["title"]) in titles:
                # 08 이전에 들어간 레시피에 분류·사진을 채운다 (한 번만, 비어 있을 때)
                old = existing.get(key(r["title"]))
                if old is not None and sync(old, r, dictionary):
                    added["updated"] = added.get("updated", 0) + 1
                continue
            bad = problems(r, dictionary)
            if bad:
                log.warning("seed 레시피 '%s' 건너뜀: %s", r["title"], "; ".join(bad))
                added["skipped"] += 1
                continue
            titles.add(key(r["title"]))
            recipe = Recipe(
                title=r["title"], description=r.get("description"), cook_time_min=r["cook_time_min"],
                difficulty=r["difficulty"], servings=r["servings"], steps=r["steps"], source="seed", reviewed=True,
                **extra_fields(r),
            )
            recipe.ingredients.extend(ingredient_rows(r, dictionary))
            db.add(recipe)
            added["recipes"] += 1
    db.commit()
    return added
