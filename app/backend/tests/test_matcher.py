"""일치율·정렬·기본 양념 토글·동의어 (POL-MATCH-01~05, AC-08, D-03·D-04)."""

from app.models import Recipe, RecipeIngredient
from app.services import matcher
from app.services.normalizer import Dictionary


def find(db, names, seasoning_on=True, min_rate=0.5, limit=10):
    return matcher.find(db, Dictionary(db), names, seasoning_on, min_rate=min_rate, limit=limit)


def by_title(matches):
    return {m.recipe.title: m for m in matches}


def test_rate_ignores_optional_and_seasoning_when_toggle_on(seeded, session_factory):
    with session_factory() as db:
        m = by_title(find(db, ["계란", "대파"]))["계란찜"]  # 계란·대파 + 물·소금(양념), 참기름(선택)
    assert (m.rate, m.missing) == (1.0, [])


def test_toggle_off_counts_seasoning_as_missing(seeded, session_factory):
    with session_factory() as db:
        m = by_title(find(db, ["계란", "대파"], seasoning_on=False))["계란찜"]
    assert m.rate == 0.5 and sorted(m.missing) == ["물", "소금"]


def test_synonyms_match(seeded, session_factory):
    with session_factory() as db:
        m = by_title(find(db, ["달걀", "파"]))["계란찜"]
    assert m.rate == 1.0


def test_specific_name_matches_generic_recipe_ingredient(seeded, session_factory):
    with session_factory() as db:
        m = by_title(find(db, ["표고버섯", "양파"]))["버섯볶음"]
    assert m.rate == 1.0


def test_sorted_rate_missing_time_and_limited(seeded, session_factory):
    """AC-08: 일치율 ↓ → 부족 재료 수 ↑ → 조리 시간 ↑, 최대 10개, 표시 기준 이상"""
    with session_factory() as db:
        ms = find(db, ["계란", "대파", "양파", "두부", "김치", "밥", "감자"])
    assert 3 <= len(ms) <= 10
    assert all(m.rate >= 0.5 for m in ms)
    keys = [(-m.rate, len(m.missing), m.recipe.cook_time_min) for m in ms]
    assert keys == sorted(keys)


def test_min_rate_filters(seeded, session_factory):
    with session_factory() as db:
        assert all(m.rate >= 0.9 for m in find(db, ["계란", "대파", "양파"], min_rate=0.9))
        assert len(find(db, ["계란", "대파", "양파"], min_rate=0.0, limit=50)) > len(find(db, ["계란", "대파", "양파"]))


def test_unreviewed_ai_recipe_not_reused(seeded, session_factory):
    """D-04: 검수되지 않은 AI 레시피는 후보에서 뺀다. 검수하면 들어온다"""
    with session_factory() as db:
        r = Recipe(title="AI 계란 대파 볶음", cook_time_min=5, difficulty="쉬움", servings=1, steps=["a", "b", "c"],
                   source="ai", reviewed=False)
        r.ingredients = [RecipeIngredient(raw_name="계란", amount="1개", position=0),
                         RecipeIngredient(raw_name="대파", amount="1대", position=1)]
        db.add(r)
        db.commit()
        assert "AI 계란 대파 볶음" not in by_title(find(db, ["계란", "대파"]))
        r.reviewed = True
        db.commit()
        assert "AI 계란 대파 볶음" in by_title(find(db, ["계란", "대파"]))
