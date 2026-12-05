"""영어 재료 이름 → 한국어 표준 이름 (TRD 7.2 서버 후처리, PRD 5.5).

비전 모델(AI-01)은 영어로 재료를 말하고, 한국어 이름은 이 표로 코드가 붙인다 (03 측정 결과, decisions D-06).
06-db-matching 에서 ingredients.aliases 로 옮긴다.
"""

import re

EN_KO: dict[str, str] = {
    # 채소
    "green onion": "대파", "scallion": "대파", "spring onion": "대파", "leek": "대파", "chive": "부추",
    "onion": "양파", "red onion": "양파", "white onion": "양파", "shallot": "샬롯",
    "garlic": "마늘", "ginger": "생강",
    "carrot": "당근", "potato": "감자", "sweet potato": "고구마",
    "cabbage": "양배추", "napa cabbage": "배추", "chinese cabbage": "배추", "bok choy": "청경채",
    "lettuce": "양상추", "romaine": "양상추", "romaine lettuce": "양상추", "iceberg lettuce": "양상추",
    "spinach": "시금치", "kale": "케일", "celery": "셀러리", "parsley": "파슬리", "basil": "바질", "dill": "딜",
    "cilantro": "고수", "mint": "민트", "perilla": "깻잎", "perilla leaf": "깻잎",
    "cucumber": "오이", "pickle": "오이피클", "zucchini": "애호박", "courgette": "애호박",
    "pumpkin": "호박", "squash": "호박", "butternut squash": "호박", "kabocha": "단호박",
    "tomato": "토마토", "cherry tomato": "방울토마토",
    "bell pepper": "파프리카", "red bell pepper": "파프리카", "green bell pepper": "피망", "yellow bell pepper": "파프리카",
    "pepper": "고추", "chili": "고추", "chili pepper": "고추", "jalapeno": "고추", "green pepper": "피망", "yellow pepper": "파프리카", "red pepper": "파프리카", "orange pepper": "파프리카",
    "eggplant": "가지", "aubergine": "가지",
    "broccoli": "브로콜리", "cauliflower": "콜리플라워", "asparagus": "아스파라거스",
    "radish": "무", "daikon": "무", "turnip": "순무",
    "mushroom": "버섯", "shiitake": "표고버섯", "enoki": "팽이버섯",
    "corn": "옥수수", "bean sprout": "콩나물", "soybean sprout": "콩나물",
    "green bean": "그린빈", "string bean": "그린빈", "pea": "완두콩", "snap pea": "완두콩", "snow pea": "완두콩",
    "bean": "콩", "edamame": "풋콩", "avocado": "아보카도", "olive": "올리브",
    # 과일
    "apple": "사과", "pear": "배", "banana": "바나나", "orange": "오렌지", "lemon": "레몬", "lime": "라임",
    "strawberry": "딸기", "grape": "포도", "mango": "망고", "pineapple": "파인애플", "watermelon": "수박",
    "melon": "멜론", "peach": "복숭아", "kiwi": "키위", "blueberry": "블루베리", "papaya": "파파야",
    "grapefruit": "자몽", "pomegranate": "석류", "fig": "무화과",
    # 단백질
    "egg": "계란", "tofu": "두부", "pork": "돼지고기", "bacon": "베이컨", "ham": "햄", "spam": "스팸", "sausage": "소시지",
    "beef": "소고기", "steak": "소고기", "chicken": "닭고기", "chicken breast": "닭가슴살", "meat": "고기",
    "fish": "생선", "salmon": "연어", "tuna": "참치", "mackerel": "고등어",
    "shrimp": "새우", "prawn": "새우", "crab": "게", "lobster": "랍스터", "crawfish": "가재", "crayfish": "가재",
    "oyster": "굴", "clam": "조개", "mussel": "홍합", "squid": "오징어", "octopus": "문어",
    # 유제품·곡물·기타
    "milk": "우유", "cheese": "치즈", "feta": "치즈", "feta cheese": "치즈", "butter": "버터", "cream": "생크림",
    "yogurt": "요거트", "bread": "빵", "toast": "빵", "rice": "밥", "noodle": "면", "kimchi": "김치",
    "mayonnaise": "마요네즈", "salt": "소금", "black pepper": "후추", "sugar": "설탕", "oil": "식용유",
    "olive oil": "올리브유", "vinegar": "식초", "soy sauce": "간장", "water": "물",
    # 03 2차 세트(냉장고·한국 재료)에서 추가 — "red pepper"·"milk"·"apple"보다 긴 구로 먼저 걸리게 한다
    "red pepper flake": "고춧가루", "red pepper powder": "고춧가루", "chili flake": "고춧가루",
    "chili powder": "고춧가루", "gochugaru": "고춧가루",
    "soy milk": "두유", "soymilk": "두유", "orange juice": "오렌지주스", "apple juice": "사과주스",
    "sesame": "참깨", "sesame seed": "참깨", "sesame oil": "참기름",
    "beet": "비트", "beetroot": "비트", "rosemary": "로즈마리",
    "cola": "콜라", "soda": "탄산음료",
}

_IRREGULAR = {"tomatoes": "tomato", "potatoes": "potato", "leaves": "leaf", "radishes": "radish", "peaches": "peach",
              "mangoes": "mango", "squashes": "squash", "anchovies": "anchovy", "chilies": "chili", "chillies": "chili"}


def _singular(word: str) -> str:
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith(("ss", "us")) and len(word) > 3:
        return word[:-1]
    return word


def to_korean(name: str) -> str | None:
    """영어 재료 이름을 한국어로. 모르면 None. 한글이 들어 있으면 그대로 돌려준다."""
    if re.search(r"[가-힣]", name):
        return name.strip()
    words = [_singular(w) for w in re.sub(r"[^a-z ]", " ", name.lower()).split()]
    # 긴 구절부터: 'red bell pepper' → 'bell pepper' → 'pepper'
    for n in range(len(words), 0, -1):
        for i in range(len(words) - n + 1):
            key = " ".join(words[i:i + n])
            if key in EN_KO:
                return EN_KO[key]
    return None
