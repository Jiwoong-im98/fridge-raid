"""식품안전나라 '조리식품의 레시피 DB'(COOKRCP01) → seed 레시피 변환 (08).

    cd app/backend
    .venv/Scripts/python -m scripts.convert_foodsafety          # 변환 + 통계
    .venv/Scripts/python -m scripts.convert_foodsafety --report  # 사전에 없는 재료 빈도만 출력

입력: stages/08-improvements/references/COOKRCP01.csv.gz (출처: 식품의약품안전처, 이용허락범위 제한 없음)
출력: app/db/seed/recipes_foodsafety.json, app/db/seed/ingredients.csv 끝에 새 재료 추가
사진은 파일을 받지 않고 원본 주소만 둔다 (D-09, 화면을 여는 브라우저가 불러온다).
"""

from __future__ import annotations

import collections
import csv
import gzip
import io
import json
import re
import sys
from pathlib import Path

from app.services.normalizer import clean, key, same_ingredient

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "stages/08-improvements/references/COOKRCP01.csv.gz"
SEED = ROOT / "app/db/seed"
OUT = SEED / "recipes_foodsafety.json"

SKIP_PATTERNS = {"후식"}  # 디저트·음료는 냉장고 재료 추천과 맞지 않는다
# 이 머리말 뒤의 재료는 선택 재료 (일치율 계산에서 뺀다)
OPTIONAL_SECTIONS = re.compile(r"소스|양념|드레싱|장식|고명|곁들|육수|토핑|가니쉬|절임|밑간|반죽|완자|고기 삶는")
SECTION_HEAD = re.compile(r"^\s*[-●·•※]*\s*\[?([가-힣A-Za-z0-9 ]{1,20}?)\]?\s*[:：]\s*")
UNIT = r"(?:kg|g|mg|ml|mL|L|l|cc|개|큰술|작은술|숟가락|스푼|컵|장|쪽|마리|알|줄기|모|대|cm|톨|봉지|팩|통|조각|송이|잎|줌|꼬집|T|t)"
AMOUNT = rf"(?:[\d./⅓⅔½¼¾\s~]+{UNIT}?(?:\([^)]*\))?|약간|적당량|적량|조금|소량)"
# 이름 앞 수식어: 떼고 사전과 맞춘다 (원래 이름은 버린다)
MODIFIERS = re.compile(r"^(다진|채 썬|저염|무염|저나트륨|냉동|손질한|손질된|데친|삶은|간|슬라이스|통|생|건|말린|볶은|구운|국산|유기농|깐|채썬|채 썬|불린)\s*")
COLOR = re.compile(r"^(홍|청|적|황|녹|빨강|빨간|노랑|노란|주황|붉은|초록|2가지색|미니|방울)\s*(?=(파프리카|피망|고추|양파|양배추|토마토))")
RENAME = {  # 같은 재료의 다른 이름 → 사전 이름
    "달걀": "계란", "메추리알": "메추리알", "쇠고기": "소고기", "한우": "소고기", "후춧가루": "후추", "흰후추": "후추",
    "올리브오일": "올리브유", "요플레": "요거트", "요구르트": "요거트", "플레인요거트": "요거트", "호상요구르트": "요거트",
    "포도씨유": "식용유", "카놀라유": "식용유", "현미유": "식용유", "통깨": "참깨", "깨": "참깨", "볶은깨": "참깨",
    "천일염": "소금", "꽃소금": "소금", "죽염": "소금", "함초소금": "소금", "마늘": "마늘", "파": "대파", "쪽파": "대파",
    "실파": "대파", "청양고추": "고추", "꽈리고추": "고추", "풋고추": "고추", "붉은고추": "고추", "홍고추": "고추",
    "양송이": "양송이버섯", "크래미": "게맛살", "크래비": "게맛살", "게살": "게맛살", "새우살": "새우", "칵테일새우": "새우",
    "건새우": "새우", "닭가슴살": "닭고기", "닭고기살": "닭고기", "닭안심": "닭고기", "연두부": "순두부", "찌개용두부": "두부",
    "물엿": "물엿", "올리고당": "물엿", "요리당": "물엿", "쌀엿": "물엿", "정종": "맛술", "청주": "맛술", "미림": "맛술",
    "생수": "물", "멸치육수": "물", "다시마육수": "물", "밥": "밥", "쌀밥": "밥", "현미밥": "밥", "잡곡밥": "밥",
    "브로컬리": "브로콜리", "샐러리": "셀러리", "들깨가루": "들깻가루", "녹말가루": "전분", "녹말": "전분", "감자전분": "전분", "물전분": "전분", "물녹말": "전분", "레몬주스": "레몬즙", "매실청": "매실액", "강즙": "생강", "생강즙": "생강", "흰후춧가루": "후추", "통후추": "후추", "쇠고기등심": "소고기", "돼지등심": "돼지고기", "달걀흰자": "계란", "달걀노른자": "계란", "어린잎채소": "어린잎", "새싹채소": "어린잎", "새싹": "어린잎", "다시마국물": "물", "닭육수": "물", "육수": "물", "콩기름": "식용유", "튀김기름": "식용유", "포도씨오일": "식용유", "검은깨": "흑임자", "연겨자": "겨자", "겨자가루": "겨자", "와사비": "겨자", "수삼": "인삼", "멥쌀": "쌀", "적채": "양배추", "실곤약": "곤약", "숙주나물": "숙주", "꽃게": "게", "강력분": "밀가루", "중력분": "밀가루", "박력분": "밀가루", "메밀면": "국수", "스파게티면": "국수", "소주": "맛술", "육수무": "무", "달걀지단": "계란", "달걀물": "계란", "통삼겹": "돼지고기", "삼겹살": "돼지고기", "바질가루": "바질", "백미": "쌀", "현미": "쌀", "날콩가루": "콩가루", "드라이이스트": "이스트", "까나리액젓": "멸치액젓", "건다시마": "다시마", "실곤약": "곤약", "스파게티": "국수", "소면": "국수", "파스타": "국수", "우동면": "국수", "중면": "국수",
}


# 08에서 사전에 더하는 재료: (이름, 분류, 동의어). 변환 데이터에 5번 이상 나온 이름 위주.
# '양념'·'견과' 분류는 변환 레시피에서 선택 재료로 둔다 (집에 늘 있는 것으로 보고 일치율에서 뺌)
ADDITIONS = [
    ("미나리", "채소", ""), ("숙주", "채소", "숙주나물"), ("쑥갓", "채소", ""), ("연근", "채소", ""), ("무순", "채소", ""),
    ("참나물", "채소", ""), ("우엉", "채소", ""), ("치커리", "채소", ""), ("어린잎", "채소", "어린잎채소;새싹채소;새싹"),
    ("고사리", "채소", ""), ("취나물", "채소", ""), ("더덕", "채소", ""), ("도라지", "채소", ""), ("콜라비", "채소", ""),
    ("달래", "채소", ""), ("호박잎", "채소", ""), ("인삼", "채소", "수삼"), ("마", "채소", "참마"), ("함초", "채소", ""),
    ("다시마", "해산물", ""), ("매생이", "해산물", ""), ("주꾸미", "해산물", "쭈꾸미"), ("전복", "해산물", ""),
    ("관자", "해산물", "가리비관자"), ("낙지", "해산물", ""), ("황태", "해산물", "북어;북어채"), ("삼치", "해산물", ""),
    ("가다랑어포", "해산물", "가쓰오부시"),
    ("쌀", "곡류·면", "백미;멥쌀;현미"), ("찹쌀", "곡류·면", ""), ("찹쌀가루", "곡류·면", ""), ("쌀가루", "곡류·면", ""),
    ("빵가루", "곡류·면", ""), ("튀김가루", "곡류·면", ""), ("라이스페이퍼", "곡류·면", ""), ("누룽지", "곡류·면", ""),
    ("메추리알", "달걀·유제품", ""), ("사워크림", "달걀·유제품", ""),
    ("유부", "콩·두부", ""), ("검은콩", "콩·두부", "서리태"), ("콩가루", "콩·두부", "날콩가루"),
    ("곤약", "가공식품", "실곤약"), ("청포묵", "가공식품", "묵"), ("게맛살", "가공식품", "크래미;맛살"),
    ("대추", "과일", ""), ("참외", "과일", ""),
    ("호두", "견과", ""), ("잣", "견과", ""), ("땅콩", "견과", ""), ("아몬드", "견과", "슬라이스아몬드;아몬드슬라이스"),
    ("견과류", "견과", ""), ("캐슈넛", "견과", ""), ("밤", "견과", ""), ("은행", "견과", ""), ("흑임자", "견과", "검은깨"),
    ("레몬즙", "양념", "레몬주스"), ("꿀", "양념", ""), ("전분", "양념", "녹말가루;녹말;감자전분;물전분;물녹말"),
    ("유자청", "양념", ""), ("매실액", "양념", "매실청"), ("카레가루", "양념", "카레"), ("파슬리가루", "양념", ""),
    ("월계수잎", "양념", ""), ("들깻가루", "양념", "들깨가루"), ("생강청", "양념", ""), ("화이트와인", "양념", ""),
    ("레드와인", "양념", ""), ("고추기름", "양념", ""), ("오레가노", "양념", ""), ("강황가루", "양념", "강황"),
    ("머스터드", "양념", "홀그레인머스터드"), ("겨자", "양념", "연겨자;겨자가루;와사비"), ("토마토소스", "양념", ""),
    ("토마토페이스트", "양념", ""), ("파프리카가루", "양념", ""), ("발사믹식초", "양념", "발사믹소스;발사믹"),
    ("멸치액젓", "양념", "액젓;까나리액젓"), ("칠리소스", "양념", ""), ("이스트", "양념", "드라이이스트"),
    ("계피가루", "양념", "계피"), ("베이킹파우더", "양념", ""), ("청국장가루", "양념", ""), ("마늘기름", "양념", ""),
    ("배즙", "양념", ""),
]
PANTRY_CATEGORIES = {"양념", "견과"}
# 사전에 없는 이름 중 양념류로 보는 끝말 (나머지 사전에 없는 재료는 주재료일 수 있어 필수로 둔다)
SEASONING_LIKE = re.compile(r"(가루|파우더|즙|청|액|액젓|젓|소스|오일|기름|시럽|장|식초|씨|술|와인|스톡|육수|국물|소금물|설탕물)$")


def add_to_dictionary() -> int:
    """ingredients.csv 끝에 ADDITIONS 중 없는 것만 더한다 (여러 번 실행해도 같다)."""
    path = SEED / "ingredients.csv"
    text = path.read_text(encoding="utf-8")
    existing = {key(r["name"]) for r in csv.DictReader(ln for ln in text.splitlines() if ln and not ln.startswith("#"))}
    new = [a for a in ADDITIONS if key(a[0]) not in existing]
    if not new:
        return 0
    block = ["# 08 추가 (2026-12-08): 식품안전나라 레시피 DB 변환에 자주 나온 재료. 이름·분류는 프로젝트에서 정함"]
    block += [f"{n},{c},{al},0" for n, c, al in new]
    path.write_text(text.rstrip("\n") + "\n" + "\n".join(block) + "\n", encoding="utf-8")
    return len(new)


def read_rows() -> list[dict]:
    with gzip.open(SRC, "rt", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def split_top(text: str) -> list[str]:
    """괄호 밖의 쉼표·줄바꿈·'[..]' 머리말에서 자른다."""
    out, buf, depth = [], "", 0
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in ",\n" and depth == 0:
            out.append(buf)
            buf = ""
        else:
            buf += ch
    out.append(buf)
    return [s.strip() for s in out if s.strip()]


def parse_item(token: str) -> list[tuple[str, str]]:
    """'양파 5g 고추장 9g' 처럼 쉼표 없이 이어진 것도 나눈다. (이름, 분량) 목록"""
    items = []
    pattern = re.compile(rf"([가-힣A-Za-z][가-힣A-Za-z ()·,]*?)\s*(\((?:[^()]*\d[^()]*|약간|적당량)\)|{AMOUNT})(?=\s|$)")
    pos = 0
    for m in pattern.finditer(token):
        name, amount = m.group(1).strip(), m.group(2).strip()
        if amount.startswith("(") and amount.endswith(")"):
            amount = amount[1:-1]
            if "," in amount:  # '(가슴살, 30g)' → 설명은 버리고 숫자가 있는 부분만
                amount = next((x.strip() for x in reversed(amount.split(",")) if re.search(r"\d", x)), amount)
        items.append((name, amount))
        pos = m.end()
    rest = token[pos:].strip()
    if not items and rest:
        items.append((rest, "약간"))
    return items


def lookup(n: str, dict_names: list[str], alias_to: dict[str, str]) -> str | None:
    n = RENAME.get(n, n)
    if key(n) in alias_to:
        return alias_to[key(n)]
    # 뒷부분이 사전 이름과 같으면 그 재료 (표고버섯 ↔ 버섯 규칙과 같음, 긴 이름 우선)
    for d in sorted(dict_names, key=len, reverse=True):
        if len(d) >= 2 and same_ingredient(n, d):
            return d
    return None


def canonical(raw: str, dict_names: list[str], alias_to: dict[str, str]) -> tuple[str, bool]:
    """(이름, 사전에 있음). 괄호 설명·색·수식어를 떼고 사전 이름에 맞춘다."""
    n = re.sub(r"\(.*?\)|<[^>]*>", "", raw).strip()
    n = re.sub(r"^[^()]*\)\s*", "", n)  # '반죽재료) 강력분'
    n = re.sub(r"^(주재료|부재료|재료|양념장|양념|소스|\d+인분 ?기준)\s*", "", n).strip()
    n = re.sub(r"(다진 ?것|채 ?썬 ?것|간 ?것|슬라이스)$", "", n).strip()
    n = re.sub(r"^(\S+)\s+", lambda m: "" if MODIFIERS.fullmatch(m.group(0)) else m.group(0), n)  # 띄어 쓴 수식어
    n = COLOR.sub("", n)
    n = clean(n.replace(" ", "")) if len(n.replace(" ", "")) <= 6 else clean(n)
    if not n:
        return "", False
    n = RENAME.get(n, n)
    hit = lookup(n, dict_names, alias_to)
    if hit:
        return hit, True
    stripped = MODIFIERS.sub("", n)  # 붙여 쓴 수식어는 뗀 결과가 사전에 있을 때만 (간장·생강 보호)
    if stripped != n and len(stripped) >= 2 and (hit := lookup(stripped, dict_names, alias_to)):
        return hit, True
    return n, False


def load_dictionary():
    lines = [ln for ln in (SEED / "ingredients.csv").read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    names, alias_to, seasonings, categories = [], {}, set(), {}
    for r in csv.DictReader(lines):
        names.append(r["name"])
        categories[r["name"]] = r["category"]
        for a in [r["name"], *r["aliases"].split(";")]:
            if a.strip():
                alias_to[key(a)] = r["name"]
        if r["is_basic_seasoning"].strip() == "1":
            seasonings.add(r["name"])
    return names, alias_to, seasonings, categories


def parse_recipe(row: dict, dict_names, alias_to) -> dict:
    text = row["RCP_PARTS_DTLS"].replace("\r", "")
    text = re.sub(r"\[\d+인분\]", "", text)
    text = re.sub(r"\[([^\]]*)\]", r"\n\1:", text)  # [소스소개] → 줄바꿈 머리말
    ingredients, seen = [], set()
    optional_section = False
    first = True
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        m = SECTION_HEAD.match(line)
        if m:
            optional_section = bool(OPTIONAL_SECTIONS.search(m.group(1)))
            line = line[m.end():]
        elif not re.search(r"\d|약간|적당량", line):
            # 분량이 하나도 없는 줄은 요리명·묶음 이름 (예: '버섯볶음', '두유 소스', '고명')
            optional_section = (not first) and bool(OPTIONAL_SECTIONS.search(line))
            first = False
            continue
        first = False
        for token in split_top(line):
            tm = SECTION_HEAD.match(token)
            if tm:
                optional_section = bool(OPTIONAL_SECTIONS.search(tm.group(1)))
                token = token[tm.end():]
            for raw, amount in parse_item(token):
                name, known = canonical(raw, dict_names, alias_to)
                if not name or len(name) > 15 or key(name) in seen:
                    continue
                seen.add(key(name))
                ingredients.append({"name": name, "amount": amount or "약간", "optional": optional_section,
                                    "_known": known, "_raw": raw})
    steps, step_images = [], []
    for i in range(1, 21):
        img = row.get(f"MANUAL_IMG{i:02d}", "").strip()
        s = row.get(f"MANUAL{i:02d}", "").strip()
        s = re.sub(r"\s+", " ", s)
        s = re.sub(r"^\d+[.)]\s*", "", s)
        s = re.sub(r"(?<=[.!?다요])\s*[a-z]$", "", s).strip()
        if s:
            steps.append(s)
            step_images.append(img if img.startswith("http") else "")
    return {"title": clean(row["RCP_NM"]), "ingredients": ingredients, "steps": steps, "step_images": step_images,
            "image": row.get("ATT_FILE_NO_MAIN", "").strip(),
            "way": row["RCP_WAY2"], "pat": row["RCP_PAT2"], "seq": row["RCP_SEQ"]}


WAY_MINUTES = {"끓이기": 30, "굽기": 25, "볶기": 15, "찌기": 30, "튀기기": 30, "기타": 20}


def named_in_title(name: str, title: str) -> bool:
    """재료 이름(두 글자 이상)이 요리 이름에 그대로 들어 있는가. 띄어쓰기는 무시한다."""
    n = name.replace(" ", "")
    return len(n) >= 2 and n in title.replace(" ", "")


def finish(p: dict, seasonings: set[str], categories: dict[str, str]) -> dict:
    ings = []
    for i in p["ingredients"]:
        optional = (i["optional"] or categories.get(i["name"]) in PANTRY_CATEGORIES
                    or (not i["_known"] and bool(SEASONING_LIKE.search(i["name"]))))
        if i["name"] in seasonings:
            optional = False  # 기본 양념은 토글이 다룬다
        if named_in_title(i["name"], p["title"]):
            optional = False  # POL-MATCH-07: 요리 이름에 나온 재료(된장국의 된장)는 핵심 재료라 선택으로 두지 않는다
        ings.append({"name": i["name"], "amount": i["amount"], "optional": optional})
    n = len(ings)
    minutes = WAY_MINUTES.get(p["way"], 20) + (5 if n > 10 else 0)
    difficulty = "쉬움" if len(p["steps"]) <= 4 and n <= 6 else "어려움" if n > 12 else "보통"
    return {
        "title": p["title"],
        "description": f"{p['pat']} · {p['way']} (식품안전나라 레시피 {p['seq']}번, 조리 시간은 조리법으로 추정)",
        "cook_time_min": minutes, "difficulty": difficulty, "servings": 1,
        "ingredients": ings, "steps": p["steps"],
        # D-09: 사진은 식품안전나라 원본 주소만 둔다 (파일은 받지 않는다)
        "category": p["pat"] or "기타", "cook_method": p["way"] or None,
        "image_url": p["image"] if p["image"].startswith("http") else None,
        "step_images": p["step_images"] if any(p["step_images"]) else None,
    }


def main() -> None:
    added = add_to_dictionary()
    dict_names, alias_to, seasonings, categories = load_dictionary()
    rows = [r for r in read_rows() if r["RCP_PAT2"] not in SKIP_PATTERNS]
    parsed = [parse_recipe(r, dict_names, alias_to) for r in rows]
    unknown = collections.Counter(i["name"] for p in parsed for i in p["ingredients"] if not i["_known"])
    print("사전에 더한 재료", added, "| 레시피", len(parsed), "재료 항목", sum(len(p["ingredients"]) for p in parsed),
          "사전 일치", sum(i["_known"] for p in parsed for i in p["ingredients"]))
    print("사전에 없는 이름 종류", len(unknown), "상위:", unknown.most_common(60))
    if "--report" in sys.argv:
        return

    own = {key(r["title"]) for r in json.loads((SEED / "recipes.json").read_text(encoding="utf-8"))["recipes"]}
    out, seen, dropped = [], set(own), collections.Counter()
    for p in parsed:
        r = finish(p, seasonings, categories)
        if key(r["title"]) in seen:
            dropped["이름 중복(직접 작성 우선·첫 번째만)"] += 1
            continue
        if not 3 <= len(r["steps"]) <= 15:
            dropped["단계 수"] += 1
            continue
        if not any(not i["optional"] and i["name"] not in seasonings for i in r["ingredients"]):
            dropped["기본 양념 외 필수 재료 없음"] += 1
            continue
        seen.add(key(r["title"]))
        out.append(r)
    OUT.write_text(json.dumps({
        "source": "식품의약품안전처 「조리식품의 레시피 DB」 (식품안전나라 Open API COOKRCP01, 공공데이터포털 15060073). "
                  "2026-12-08 내려받음. 이용허락범위 제한 없음",
        "license": "공공데이터. 출처: 식품의약품안전처 식품안전나라 (https://www.foodsafetykorea.go.kr)",
        "note": "scripts/convert_foodsafety.py 로 변환. 재료 이름은 사전에 맞춰 바꿨고, 소스·양념·장식 묶음, "
                "양념·견과 분류, 사전에 없는 양념류(…가루·즙·청·소스 등)는 optional. 사전에 없는 주재료와 요리 이름에 나온 재료(된장국의 된장)는 필수. 조리 시간·난이도는 추정, 분량은 원문(1인분 기준). 사진은 쓰지 않음",
        "recipes": out,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    req = [sum(1 for i in r["ingredients"] if not i["optional"] and i["name"] not in seasonings) for r in out]
    print("저장", len(out), "개 | 버림", dict(dropped), "| 필수 재료 수 중앙값", sorted(req)[len(req) // 2])


if __name__ == "__main__":
    main()
