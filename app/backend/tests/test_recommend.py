"""API-02~05. 생성 개수 검증(#7), 버리는 레시피(#2), ERR-03·05·08, 재추천(FR-REC-07)."""

import uuid

from app.errors import AppError
from app.models import Analysis, Ingredient, Recipe
from tests.conftest import recipe


def new_analysis(session_factory) -> str:
    with session_factory() as db:
        a = Analysis(id=uuid.uuid4(), status="awaiting_confirmation")
        db.add(a)
        db.commit()
        return str(a.id)


def recommend(client, analysis_id, ingredients=("계란", "대파"), **kw):
    return client.post("/api/recipes/recommend", json={"analysis_id": analysis_id, "ingredients": list(ingredients), **kw})


THREE = {"recipes": [
    recipe("계란 볶음"),
    recipe("대파 계란국", (("계란", "2개"), ("대파", "1대"), ("물", "500ml"))),
    recipe("돼지고기 계란 볶음", (("계란", "2개"), ("돼지고기", "100g"), ("간장", "1큰술"))),
]}


def test_recommend_ok(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push(THREE)
    res = recommend(client, aid, filters={"max_time": 20, "difficulty": "쉬움"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "completed" and body["generated_count"] == 3 and body["shortfall"] == 0
    recs = body["recommendations"]
    assert [r["rank"] for r in recs] == [1, 2, 3]
    assert all(r["source"] == "ai" for r in recs)
    # 돼지고기는 확정 재료 밖 → 부족 재료, 일치율 1/2 → 마지막 (POL-GEN-02, POL-MATCH-03)
    assert recs[-1]["title"] == "돼지고기 계란 볶음"
    assert recs[-1]["missing"] == ["돼지고기"] and recs[-1]["match_rate"] == 0.5
    assert recs[0]["match_rate"] == 1.0 and recs[0]["missing"] == []

    prompt = llm.calls[0]["prompt"]
    assert "정확히 3개" in prompt and "계란, 대파" in prompt and "조리 시간 20분 이내, 난이도 쉬움" in prompt
    assert llm.calls[0]["model"] == "exaone3.5:7.8b"

    with session_factory() as db:
        r = db.get(Recipe, recs[0]["recipe_id"])
        assert (r.source, r.reviewed, r.model_version, r.prompt_version) == ("ai", False, "exaone3.5:7.8b", "generate_v3")


def test_seasoning_toggle_off_counts_seasoning_as_missing(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push({"recipes": [recipe("계란 볶음")]}, {"recipes": [recipe("다른 볶음"), recipe("또 다른 볶음")]})
    res = recommend(client, aid, basic_seasoning_on=False)
    first = next(r for r in res.json()["recommendations"] if r["title"] == "계란 볶음")
    assert first["missing"] == ["소금"]  # FR-ING-04


# ERR-03 / AC-05 서버 쪽: 확정 재료 0개
def test_zero_ingredients_is_err03(client, llm, session_factory):
    aid = new_analysis(session_factory)
    for ingredients in ([], ["", "  "]):
        res = recommend(client, aid, ingredients)
        assert res.status_code == 400 and res.json()["error"]["code"] == "ERR-03"
    assert llm.calls == []


def test_shortfall_rerequests_remaining_once(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push({"recipes": THREE["recipes"][:2]}, {"recipes": [recipe("남은 하나")]})
    body = recommend(client, aid).json()
    assert body["generated_count"] == 3 and body["shortfall"] == 0
    assert "정확히 1개" in llm.calls[1]["prompt"]  # 부족분만 재요청 (#7)


def test_shortfall_reported_when_still_short(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push({"recipes": [recipe("하나")]}, {"recipes": [recipe("하나")]})  # 두 번째는 같은 제목 → 버림
    body = recommend(client, aid).json()
    assert body["generated_count"] == 1 and body["shortfall"] == 2
    assert len(llm.calls) == 2


def test_invalid_recipes_are_dropped(client, llm, session_factory):
    aid = new_analysis(session_factory)
    bad_steps = recipe("단계 부족", steps=2)
    only_seasoning = recipe("양념만", (("소금", "약간"), ("간장", "1큰술")))  # 기본 양념 외 재료 0개 (#2)
    llm.push({"recipes": [bad_steps, only_seasoning, recipe("정상")]},
             {"recipes": [recipe("정상 2"), recipe("정상 3")]})
    body = recommend(client, aid).json()
    assert sorted(r["title"] for r in body["recommendations"]) == ["정상", "정상 2", "정상 3"]


def test_all_rejected_is_err08_empty_success(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push({"recipes": [recipe("단계 부족", steps=1)]}, {"recipes": [recipe("또 부족", steps=1)]})
    res = recommend(client, aid)
    assert res.status_code == 200
    body = res.json()
    assert body["recommendations"] == [] and body["empty_reason"] == "no_match" and body["status"] == "completed"


def test_schema_violation_twice_is_err05(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push("{}", "nope")
    res = recommend(client, aid)
    assert res.status_code == 502
    err = res.json()["error"]
    assert err["code"] == "ERR-05" and err["step"] == "recommend"
    with session_factory() as db:
        a = db.get(Analysis, uuid.UUID(aid))
        assert (a.status, a.failed_step) == ("failed", "recommend")
        assert a.confirmed_json["ingredients"] == ["계란", "대파"]  # 다시 시도용으로 남는다 (AC-11)


def test_timeout_on_rerequest_returns_partial(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push({"recipes": [recipe("하나")]}, AppError("ERR-06", "recommend"))
    body = recommend(client, aid).json()
    assert body["generated_count"] == 1 and body["shortfall"] == 2


def test_connection_error_is_err04(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push(AppError("ERR-04", "recommend"))
    assert recommend(client, aid).status_code == 503


def test_rerecommend_replaces_previous(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push(THREE, {"recipes": [recipe("새 레시피 1"), recipe("새 레시피 2"), recipe("새 레시피 3")]})
    recommend(client, aid)
    recommend(client, aid, ["계란"])
    detail = client.get(f"/api/analyses/{aid}").json()
    assert [r["title"] for r in detail["recommendations"]] == ["새 레시피 1", "새 레시피 2", "새 레시피 3"]
    assert detail["confirmed"]["ingredients"] == ["계란"]


def test_unknown_analysis_is_404(client, llm):
    res = recommend(client, str(uuid.uuid4()))
    assert res.status_code == 404 and res.json()["error"]["code"] == "NOT_FOUND"


def test_recipe_detail_with_owned(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push(THREE)
    recs = recommend(client, aid).json()["recommendations"]
    pork = next(r for r in recs if r["title"] == "돼지고기 계란 볶음")
    detail = client.get(f"/api/recipes/{pork['recipe_id']}", params={"analysis_id": aid}).json()
    owned = {i["name"]: i["owned"] for i in detail["ingredients"]}
    assert owned == {"계란": True, "돼지고기": False, "간장": True}
    assert [i["is_basic_seasoning"] for i in detail["ingredients"]] == [False, False, True]
    assert detail["source"] == "ai" and detail["reviewed"] is False and len(detail["steps"]) == 4
    plain = client.get(f"/api/recipes/{pork['recipe_id']}").json()
    assert all(i["owned"] is None for i in plain["ingredients"])
    assert client.get("/api/recipes/9999").status_code == 404


def test_analysis_detail_shows_error(client, llm, session_factory):
    aid = new_analysis(session_factory)
    llm.push(AppError("ERR-06", "recommend"))
    recommend(client, aid)
    detail = client.get(f"/api/analyses/{aid}").json()
    assert detail["status"] == "failed"
    assert detail["error"]["code"] == "ERR-06" and detail["error"]["step"] == "recommend"


def test_ingredient_autocomplete(client, session_factory):
    with session_factory() as db:
        db.add_all([Ingredient(name="대파", aliases=["파", "쪽파"], category="채소"),
                    Ingredient(name="파프리카", aliases=["피망"], category="채소"),
                    Ingredient(name="두부", aliases=[], category="가공")])
        db.commit()
    names = [i["name"] for i in client.get("/api/ingredients", params={"q": "파"}).json()]
    assert names == ["파프리카", "대파"]  # 이름 일치가 먼저, 그다음 aliases 일치
    assert client.get("/api/ingredients", params={"q": "피"}).json()[0]["name"] == "파프리카"
    assert client.get("/api/ingredients", params={"q": ""}).status_code == 422


# --- 06: DB 우선 추천 (POL-GEN-01, AC-06·07) ---

def test_db_three_or_more_skips_llm(client, llm, session_factory, seeded, caplog):
    """AC-07: DB 결과가 3개 이상이면 LLM 을 부르지 않는다 (로그로 확인)"""
    caplog.set_level("INFO", logger="app.api.recipes")
    aid = new_analysis(session_factory)
    body = recommend(client, aid, ["계란", "대파"]).json()
    assert llm.calls == []
    assert "LLM 생성 생략" in caplog.text
    # POL-MATCH-05 최대 10개. 08 POL-MATCH-06 으로 대파만 겹치는 50% 결과(콩나물국 등)는 빠진다
    assert 3 <= body["db_count"] == len(body["recommendations"]) <= 10
    assert "콩나물국" not in {r["title"] for r in body["recommendations"]}
    assert body["generated_count"] == 0 and body["shortfall"] == 0
    assert {r["source"] for r in body["recommendations"]} == {"seed"}
    rates = [r["match_rate"] for r in body["recommendations"]]
    assert rates == sorted(rates, reverse=True) and min(rates) >= 0.5


def test_db_two_generates_only_one(client, llm, session_factory, seeded):
    """AC-06: DB 2개 → 1개만 생성해 3개. 생성 레시피는 목록 끝에 붙는다"""
    aid = new_analysis(session_factory)
    llm.push({"recipes": [recipe("미역 소고기 볶음", (("미역", "10g"), ("소고기", "100g"), ("간장", "1큰술")))]})
    body = recommend(client, aid, ["미역", "소고기"]).json()
    assert len(llm.calls) == 1
    assert "1" in llm.calls[0]["prompt"]
    assert (body["db_count"], body["generated_count"], body["shortfall"]) == (2, 1, 0)
    assert [r["source"] for r in body["recommendations"]] == ["seed", "seed", "ai"]
    assert [r["title"] for r in body["recommendations"]][:2] == ["소고기미역국", "소고기장조림"]


def test_generation_failure_still_returns_db_results(client, llm, session_factory, seeded):
    aid = new_analysis(session_factory)
    llm.push(AppError("ERR-04", "recommend"))
    res = recommend(client, aid, ["미역", "소고기"])
    assert res.status_code == 200
    body = res.json()
    assert body["generation_error"] == "ERR-04"
    assert (body["db_count"], body["shortfall"]) == (2, 1)
    assert client.get(f"/api/analyses/{aid}").json()["status"] == "completed"


def test_generated_title_same_as_db_is_dropped(client, llm, session_factory, seeded):
    aid = new_analysis(session_factory)
    llm.push({"recipes": [recipe("소고기미역국", (("미역", "10g"), ("소고기", "100g")))]},
             {"recipes": [recipe("미역 소고기 볶음", (("미역", "10g"), ("소고기", "100g")))]})
    body = recommend(client, aid, ["미역", "소고기"]).json()
    assert [r["title"] for r in body["recommendations"]] == ["소고기미역국", "소고기장조림", "미역 소고기 볶음"]


def test_seed_recipe_detail_marks_seasoning_from_dictionary(client, llm, session_factory, seeded):
    aid = new_analysis(session_factory)
    first = recommend(client, aid, ["계란", "대파"]).json()["recommendations"]
    rid = next(r["recipe_id"] for r in first if r["title"] == "계란찜")
    detail = client.get(f"/api/recipes/{rid}", params={"analysis_id": aid}).json()
    rows = {i["name"]: (i["is_basic_seasoning"], i["owned"], i["is_optional"]) for i in detail["ingredients"]}
    assert rows["물"] == (True, True, False)
    assert rows["참기름"] == (True, True, True)
    assert rows["계란"] == (False, True, False)
