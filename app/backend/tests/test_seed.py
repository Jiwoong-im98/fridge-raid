"""seed 파일 검사 (D-02, #2, TRD 6.3)."""

from app.models import Ingredient, Recipe
from app.services import en_ko, prompts, seed
from app.services.normalizer import Dictionary


def test_seed_loads_all(seeded, session_factory):
    assert seeded == {"ingredients": 221, "recipes": 50, "skipped": 0}  # 사전 137 + 08 추가 84
    with session_factory() as db:
        assert db.query(Recipe).filter(Recipe.source == "seed").count() == 50
        again = seed.load(db, seed.seed_dir(), public=False)
    assert again == {"ingredients": 0, "recipes": 0, "skipped": 0}  # 이미 있는 것은 다시 넣지 않는다


def test_basic_seasonings_are_flagged(seeded, session_factory):
    with session_factory() as db:
        dic = Dictionary(db)
    for name in prompts.BASIC_SEASONINGS:
        assert dic.lookup(name) in dic.seasoning_ids, name


def test_recognizer_names_are_in_dictionary(seeded, session_factory):
    """인식 결과(영한 대응표의 한국어 이름)가 모두 사전에 있어야 ingredient_id 가 붙는다"""
    korean = {v for m in vars(en_ko).values() if isinstance(m, dict) for v in m.values() if isinstance(v, str)
              and any("가" <= c <= "힣" for c in v)}
    with session_factory() as db:
        dic = Dictionary(db)
    assert sorted(n for n in korean if dic.lookup(n) is None) == []


def test_every_seed_recipe_has_non_seasoning_required(seeded, session_factory):
    with session_factory() as db:
        dic = Dictionary(db)
        for r in db.query(Recipe).filter(Recipe.source == "seed"):
            req = [i for i in r.ingredients if not i.is_optional]
            assert any(not dic.is_seasoning(i.raw_name, i.ingredient_id) for i in req), r.title
            assert all(i.ingredient_id is not None for i in r.ingredients), r.title


def test_title_ingredients_are_required():
    """POL-MATCH-07: 된장국의 된장처럼 요리 이름에 나온 재료는 선택 재료가 아니다 (공공 레시피 포함)."""
    files = seed.recipe_files(seed.seed_dir())
    assert len(files) >= 2
    for path in files:
        for r in seed.read_recipes(path):
            title = r["title"].replace(" ", "")
            for i in r["ingredients"]:
                name = i["name"].replace(" ", "")
                assert not (i.get("optional") and len(name) >= 2 and name in title), (path.name, r["title"], i["name"])


def test_problems_rejects_seasoning_only_recipe(seeded, session_factory):
    with session_factory() as db:
        dic = Dictionary(db)
    bad = {"title": "소금물", "difficulty": "쉬움", "steps": ["a", "b", "c"],
           "ingredients": [{"name": "소금"}, {"name": "물"}, {"name": "계란", "optional": True}]}
    assert any("#2" in p for p in seed.problems(bad, dic))


def test_aliases_loaded(seeded, session_factory):
    with session_factory() as db:
        egg = db.query(Ingredient).filter(Ingredient.name == "계란").one()
    assert "달걀" in egg.aliases
