"""08-improvements: 생성 레시피의 단계-재료 목록 맞추기, 생성 프롬프트 v2."""

from app.schemas.llm import GeneratedRecipe
from app.services import prompts
from app.services.generator import fill_from_steps
from tests.conftest import recipe


def make(ingredients, steps):
    r = recipe(ingredients=ingredients)
    r["steps"] = steps
    return GeneratedRecipe.model_validate(r)


def test_fill_adds_seasoning_and_owned_ingredient_from_steps():
    r = make((("브로콜리", "1개"), ("식초", "1큰술")),
             ["브로콜리를 데친다.", "식초와 설탕을 섞는다.", "참기름을 뿌리고 당근을 곁들인다."])
    added = fill_from_steps(r, ["브로콜리", "당근", "망고"])
    assert added == ["당근", "설탕", "참기름"]
    names = {i.name: i.amount for i in r.ingredients}
    assert names["당근"] == "적당량" and names["설탕"] == "약간"
    assert "망고" not in names  # 단계에 없는 재료는 넣지 않는다


def test_fill_skips_listed_synonyms_and_one_letter_names():
    r = make((("다진마늘", "1작은술"), ("대파", "1대")),
             ["다진 마늘을 볶는다.", "국물이 줄면 대파를 넣는다.", "물을 붓는다."])
    assert fill_from_steps(r, ["대파", "파"]) == []  # 다진마늘=다진 마늘, 물·파는 한 글자라 건너뜀


def test_generate_v2_prompt_formats():
    text = prompts.load("generate_v2").format(count=2, ingredients="브로콜리, 망고", seasonings="소금", filters="없음")
    assert "정확히 2개" in text and "어울리지 않는 재료" in text and "{" not in text


def test_generate_fills_steps_and_logs(client, llm, session_factory):
    from tests.test_recommend import new_analysis, recommend
    aid = new_analysis(session_factory)
    r1 = recipe("계란 볶음")
    r1["steps"] = ["계란을 푼다.", "참기름을 두른다.", "대파를 넣는다.", "간장으로 간한다."]
    llm.responses = [{"recipes": [r1, recipe("대파 계란국"), recipe("계란말이")]}]
    res = recommend(client, aid, ingredients=("계란", "대파", "케일"))
    assert res.status_code == 200
    detail = client.get(f"/api/recipes/{next(x['recipe_id'] for x in res.json()['recommendations'] if x['title'] == '계란 볶음')}").json()
    names = [i["name"] for i in detail["ingredients"]]
    assert "참기름" in names and "간장" in names


def test_cooking_ingredients_drops_fruit_and_drinks_but_keeps_lemon():
    from app.services.generator import cooking_ingredients
    cat = {"바나나": "과일", "사과": "과일", "레몬": "과일", "콜라": "음료", "호박": "채소", "새우": "해산물"}.get
    keep, out = cooking_ingredients(["바나나", "사과", "호박", "콜라", "새우", "레몬", "미등록재료"], cat)
    assert keep == ["호박", "새우", "레몬", "미등록재료"]
    assert out == ["바나나", "사과", "콜라"]


def test_cooking_ingredients_keeps_all_when_only_fruit():
    from app.services.generator import cooking_ingredients
    keep, out = cooking_ingredients(["바나나", "사과"], {"바나나": "과일", "사과": "과일"}.get)
    assert keep == ["바나나", "사과"] and out == []


def test_public_recipes_load_incrementally(seeded, session_factory):
    """식품안전나라 변환분: 이미 데이터가 있는 DB에 더해지고, 버리는 것이 없고, 다시 넣지 않는다."""
    from app.models import Recipe
    from app.services import seed

    with session_factory() as db:
        added = seed.load(db, seed.seed_dir())
        assert added["ingredients"] == 0 and added["skipped"] == 0
        assert added["recipes"] >= 900
        assert seed.load(db, seed.seed_dir())["recipes"] == 0
        # 직접 작성분과 같은 제목은 직접 작성분이 남는다 (가지볶음 등)
        assert db.query(Recipe).filter(Recipe.title == "가지볶음").count() == 1


def test_public_recipes_have_required_known_ingredient():
    import json

    from app.services import seed
    data = json.loads((seed.seed_dir() / "recipes_foodsafety.json").read_text(encoding="utf-8"))
    assert "식품의약품안전처" in data["source"]
    for r in data["recipes"]:
        assert 3 <= len(r["steps"]) <= 15, r["title"]
        assert all("\n" not in s for s in r["steps"]), r["title"]
        assert any(not i["optional"] for i in r["ingredients"]), r["title"]


def test_api08_lists_by_category_and_search(client, seeded, session_factory):
    from app.services import seed
    with session_factory() as db:
        seed.load(db, seed.seed_dir())
    body = client.get("/api/recipes", params={"limit": 5}).json()
    names = [c["name"] for c in body["categories"]]
    assert names[:4] == ["반찬", "국&찌개", "밥", "일품"] and "후식" not in names
    assert body["total"] >= 1000 and len(body["items"]) == 5
    assert body["items"][0]["image_url"].startswith("http")  # 사진 있는 레시피가 먼저 (D-09)

    soup = client.get("/api/recipes", params={"category": "국&찌개", "limit": 200}).json()
    assert soup["total"] == next(c["count"] for c in body["categories"] if c["name"] == "국&찌개")
    assert all(i["category"] == "국&찌개" for i in soup["items"])

    hit = client.get("/api/recipes", params={"q": "두부"}).json()
    assert hit["total"] > 0  # 제목이나 재료에 '두부'


def test_recipe_detail_has_images_aligned_with_steps(client, seeded, session_factory):
    from app.models import Recipe
    from app.services import seed
    with session_factory() as db:
        seed.load(db, seed.seed_dir())
        rid = db.query(Recipe).filter(Recipe.image_url.isnot(None)).first().id
        own = db.query(Recipe).filter(Recipe.title == "계란말이").one()
        assert own.category == "반찬" and own.image_url is None
    d = client.get(f"/api/recipes/{rid}").json()
    assert d["image_url"].startswith("http") and d["category"]
    assert len(d["step_images"]) == len(d["steps"])


def test_seed_sync_updates_changed_recipe_keeps_id(seeded, session_factory, tmp_path):
    """seed 파일 내용이 바뀌면 이미 들어간 레시피를 맞춘다 (id 유지, 08)."""
    import json
    import shutil

    from app.models import Recipe
    from app.services import seed

    src = seed.seed_dir()
    shutil.copy(src / "ingredients.csv", tmp_path / "ingredients.csv")
    data = json.loads((src / "recipes.json").read_text(encoding="utf-8"))
    with session_factory() as db:
        before = db.query(Recipe).filter(Recipe.title == "계란말이").one()
        rid = before.id
    r = next(x for x in data["recipes"] if x["title"] == "계란말이")
    r["ingredients"][0]["optional"] = True
    r["cook_time_min"] = 99
    (tmp_path / "recipes.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with session_factory() as db:
        assert seed.load(db, tmp_path, public=False)["updated"] == 1
        after = db.query(Recipe).filter(Recipe.title == "계란말이").one()
        assert after.id == rid and after.cook_time_min == 99 and after.ingredients[0].is_optional
        assert "updated" not in seed.load(db, tmp_path, public=False)  # 다시 돌리면 바뀌는 것 없음



def test_recommend_db_first_then_generate(client, llm, session_factory):
    """generate=false: DB 매칭만 하고 LLM 은 부르지 않는다. 부족분은 generation_pending.
    다시 generate=true 로 부르면 채운다 (08: 저장된 레시피 먼저 보여 주기)."""
    from tests.test_recommend import THREE, new_analysis

    aid = new_analysis(session_factory)
    body = {"analysis_id": aid, "ingredients": ["계란", "대파"], "basic_seasoning_on": True}
    first = client.post("/api/recipes/recommend", json={**body, "generate": False}).json()
    assert llm.calls == [] and first["generated_count"] == 0
    assert first["generation_pending"] is True and first["empty_reason"] is None  # 레시피 0개여도 '없음'이 아니다
    llm.push(THREE)
    second = client.post("/api/recipes/recommend", json=body).json()
    assert second["generation_pending"] is False and second["generated_count"] == 3 and len(llm.calls) == 1


def test_fruit_only_generation_prompt(client, llm, session_factory, seeded):
    """과일만 있으면 볶음·조림 양념을 빼고 과일 요리 조건을 붙인다. 다른 재료가 섞이면 그대로 (08)."""
    from app.services.generator import FRUIT_ONLY_NOTE
    from tests.test_recommend import THREE, new_analysis

    aid = new_analysis(session_factory)
    llm.push(THREE)
    client.post("/api/recipes/recommend", json={"analysis_id": aid, "ingredients": ["바나나", "사과"]})
    prompt = llm.calls[-1]["prompt"]
    assert FRUIT_ONLY_NOTE in prompt and "간장" not in prompt.split("기본 양념:")[1].splitlines()[0]

    aid = new_analysis(session_factory)
    llm.push(THREE)
    client.post("/api/recipes/recommend", json={"analysis_id": aid, "ingredients": ["바나나", "레몬"]})
    prompt = llm.calls[-1]["prompt"]
    assert FRUIT_ONLY_NOTE not in prompt and "간장" in prompt  # 레몬은 요리 재료로 본다


def test_boundary_match_needs_main_ingredient(seeded, session_factory):
    """POL-MATCH-06: 일치율이 기준(50%)과 같으면 주재료가 있어야 한다. 기준을 넘으면 그대로."""
    from app.models import Recipe, RecipeIngredient
    from tests.test_matcher import by_title, find

    with session_factory() as db:
        for title, names in (("장어 우유찜", ["장어", "우유"]), ("우유 계란빵", ["우유", "계란"])):
            r = Recipe(title=title, cook_time_min=10, difficulty="쉬움", servings=1, steps=["a", "b", "c"], source="seed")
            r.ingredients = [RecipeIngredient(raw_name=n, amount="1", position=i) for i, n in enumerate(names)]
            db.add(r)
        db.commit()
        titles = by_title(find(db, ["우유"], limit=50))
        assert "장어 우유찜" not in titles  # 곁재료 우유만 → 50%, 주재료 장어 없음
        assert "우유 계란빵" in titles  # 주재료 우유 있음 → 50%여도 남는다
        assert "계란볶음밥" in by_title(find(db, ["계란", "대파"], limit=50))  # 67%: 첫 재료(밥)가 없어도 남는다
