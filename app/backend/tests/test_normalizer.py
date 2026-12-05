from app.schemas.llm import DetectedIngredient
from app.services.normalizer import normalize_detected, same_ingredient


def d(name, conf=0.9, qty=""):
    return DetectedIngredient(name=name, confidence=conf, quantity=qty)


def test_english_mapped_korean_kept_unknown_separated():
    out = normalize_detected([d("tomatoes"), d("두부"), d("  bok choy "), d("Tropicana"), d("tropicana")])
    assert [i.name for i in out.ingredients] == ["토마토", "두부", "청경채"]
    assert out.unregistered == ["Tropicana"]


def test_duplicates_merged_keep_higher_confidence():
    out = normalize_detected([d("egg", 0.3), d("eggs", 0.8), d("계란", 0.6)])
    assert len(out.ingredients) == 1
    assert out.ingredients[0].confidence == 0.8 and not out.ingredients[0].low_confidence


def test_pepper_flakes_are_gochugaru():
    assert normalize_detected([d("red pepper flakes")]).ingredients[0].name == "고춧가루"


def test_same_ingredient():
    assert same_ingredient("돼지고기 목살", "돼지고기")
    assert same_ingredient("다진마늘", "다진 마늘")
    assert not same_ingredient("파", "파프리카")  # 한 글자는 포함 관계로 보지 않는다
    assert not same_ingredient("양파", "대파")


def test_same_ingredient_suffix_and_token_rules():
    assert same_ingredient("표고버섯", "버섯")  # 뒷부분 = 중심어
    assert same_ingredient("맛소금", "소금")
    assert same_ingredient("다진 마늘", "마늘")
    assert not same_ingredient("오이피클", "오이")  # 앞부분만 같으면 다른 재료
    assert not same_ingredient("고춧가루", "고추")
    assert not same_ingredient("두유", "우유")
