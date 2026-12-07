"""OCR 보조 실험 (2026-12-06, 사용자 요청 — 07 전 추가 범위).

비전 모델(qwen2.5vl:3b, recognize_v3) 결과에 RapidOCR(PP-OCRv5 한국어)로 읽은 글자 중
재료 사전·영한 대응표와 맞는 것만 더했을 때 재현율·오인식이 어떻게 바뀌는지 본다.
채점은 eval_vision.match 를 그대로 쓴다 (03 과 같은 기준).

레시피 쪽 효과: 실제 seed 를 SQLite 에 넣고, 인식 재료로 DB 매칭(50% 이상, 최대 10개)을 돌려
'정답 재료로 추천했을 때'의 결과와 몇 개 겹치는지 센다.

사진 묶음
- 03 (기본): 03 의 40장. 비전 결과는 저장된 v3 JSON 을 다시 쓴다
- user: 사용자가 직접 찍은 사진 (`references/user_photos/`, 안내는 그 폴더 README).
  비전 모델은 앱과 같은 방식(1280px 로 줄인 JPEG + recognize_v3)으로 실제 호출하고 결과를 저장해 다시 쓴다

실행: cd app/backend && .venv/Scripts/python.exe -m scripts.eval_ocr [--set user] [--rerun]
  --rerun: 저장된 OCR·비전 결과를 버리고 다시 돌린다
"""

from __future__ import annotations

import base64
import csv
import json
import re
import sys
import time
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# eval_vision 은 import 할 때 sys.argv[2] 를 프롬프트 이름으로 읽는다 → 이 스크립트의 인자를 먼저 빼 둔다
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]

from app.config import Settings
from app.db import Base
from app.schemas.llm import DetectedIngredients
from app.services import matcher, seed
from app.services.en_ko import to_korean
from app.services.image import resize_to_jpeg
from app.services.normalizer import Dictionary, key
from scripts.eval_vision import HANGUL, OLLAMA, REF, load_truth, match

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "stages/03-ai-validation/output/ocr"
USER_DIR = REF / "user_photos"
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp"}
MIN_SCORE = 0.8  # OCR 글자 신뢰도 하한
MIN_EN_LEN = 3


# ---------- OCR ----------

def ocr_engine():
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

    return RapidOCR(params={"Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5,
                            "Rec.model_type": ModelType.MOBILE})


def run_ocr(paths: dict[str, Path]) -> dict[str, dict]:
    eng = ocr_engine()
    out = {}
    for f, path in paths.items():
        t0 = time.perf_counter()
        r = eng(str(path))
        out[f] = {"sec": round(time.perf_counter() - t0, 2),
                  "texts": [[t, round(float(s), 3)] for t, s in zip(r.txts or [], r.scores or [])]}
        print(f"  OCR {f}: {out[f]['sec']}s {len(out[f]['texts'])}개", flush=True)
    return out


def ocr_ingredients(texts: list[list], dictionary: Dictionary) -> list[tuple[str, str]]:
    """OCR 글자 → (재료 이름, 근거 글자). 사전 이름·동의어와 낱말 단위로 맞을 때만.
    브랜드·광고 문구(Tropicana, 저지방 등)는 사전에 없으므로 버려진다."""
    found: list[tuple[str, str]] = []
    for text, score in texts:
        if score < MIN_SCORE:
            continue
        if HANGUL.search(text):
            for tok in re.findall(r"[가-힣]{2,}", text):
                i = dictionary.lookup(tok)
                if i is None:  # 뒤가 중심어인 합성어: '국산콩두부' → 두부. 가장 긴 사전 이름을 고른다
                    hits = [(len(k), iid) for k, iid in dictionary.by_key.items() if len(k) >= 2 and tok.endswith(k)]
                    i = max(hits)[1] if hits else None
                if i is not None:
                    found.append((dictionary.names[i], text))
        else:
            words = [w for w in re.sub(r"[^A-Za-z ]", " ", text).split() if len(w) >= MIN_EN_LEN]
            ko = to_korean(" ".join(words)) if words else None
            if ko:
                found.append((ko, text))
    return found


# ---------- 비전 (user 묶음만 실제 호출) ----------

def run_vision(paths: dict[str, Path]) -> dict[str, dict]:
    import httpx

    s = Settings()
    prompt = (Path(__file__).resolve().parents[1] / f"app/prompts/{s.recognize_prompt}.txt").read_text(encoding="utf-8")
    body_base = {"model": s.vision_model, "stream": False, "format": DetectedIngredients.model_json_schema(),
                 "keep_alive": "5m",
                 "options": {"temperature": 0, "num_ctx": s.ollama_num_ctx, "num_predict": s.recognize_num_predict}}
    out = {}
    with httpx.Client() as client:
        for f, path in paths.items():
            img = base64.b64encode(resize_to_jpeg(path.read_bytes())).decode()
            body = {**body_base, "messages": [{"role": "user", "content": prompt, "images": [img]}]}
            t0 = time.perf_counter()
            res = client.post(f"{OLLAMA}/api/chat", json=body, timeout=180)
            res.raise_for_status()
            sec = round(time.perf_counter() - t0, 2)
            try:
                detected = [x.model_dump() for x in
                            DetectedIngredients.model_validate_json(res.json()["message"]["content"]).ingredients]
            except Exception as e:  # noqa: BLE001 — 스키마 위반은 빈 결과로 기록
                detected, sec = [], sec
                print(f"  비전 {f}: 스키마 위반 {str(e).splitlines()[0]}", flush=True)
            out[f] = {"wall_sec": sec, "detected": detected, "prompt_version": s.recognize_prompt,
                      "model": s.vision_model}
            print(f"  비전 {f}: {sec}s {[d['name'] for d in detected]}", flush=True)
    return out


# ---------- 묶음별 입력 ----------

def load_set(name: str, rerun: bool) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], str]:
    """(정답, 비전 결과, OCR 결과, 기준선 설명)"""
    if name == "03":
        truth = {t["file"]: t for t in load_truth()}
        baseline = ROOT / "stages/03-ai-validation/output/vision/qwen2.5vl_3b_recognize_v3_40.json"
        vision = {r["file"]: r for r in json.loads(baseline.read_text(encoding="utf-8"))["results"]}
        paths = {f: REF / "photos" / f for f in truth}
        desc = f"`{baseline.name}` + 대응표 후처리"
    else:
        csv_path = USER_DIR / "ground_truth.csv"
        rows = [r for r in csv.DictReader(open(csv_path, encoding="utf-8-sig")) if r.get("file", "").strip()]
        truth = {}
        for r in rows:
            f = r["file"].strip()
            if not (USER_DIR / f).exists():
                print(f"  건너뜀: {f} 사진 파일이 없음", flush=True)
                continue
            truth[f] = {"file": f, "scene": (r.get("scene") or "").strip() or "직접 촬영",
                        "ingredients": [x.strip() for x in r["ingredients"].split(";") if x.strip()],
                        "optional": [x.strip() for x in (r.get("optional") or "").split(";") if x.strip()]}
        listed = set(truth)
        extra = sorted(p.name for p in USER_DIR.iterdir() if p.suffix.lower() in PHOTO_EXT and p.name not in listed)
        if extra:
            print(f"  정답 표에 없어 건너뜀: {', '.join(extra)}", flush=True)
        paths = {f: USER_DIR / f for f in truth}
        cache = OUT / "user_vision.json"
        vision = {} if rerun or not cache.exists() else json.loads(cache.read_text(encoding="utf-8"))
        todo = {f: p for f, p in paths.items() if f not in vision}
        if todo:
            vision.update(run_vision(todo))
            cache.write_text(json.dumps(vision, ensure_ascii=False, indent=1), encoding="utf-8")
        desc = "앱과 같은 방식으로 실제 호출(1280px JPEG, recognize_v3) + 대응표 후처리"

    raw_path = OUT / ("ocr_raw_40.json" if name == "03" else "user_ocr_raw.json")
    raw = {} if rerun or not raw_path.exists() else json.loads(raw_path.read_text(encoding="utf-8"))
    todo = {f: p for f, p in paths.items() if f not in raw}
    if todo:
        raw.update(run_ocr(todo))
        raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    return truth, vision, raw, desc


# ---------- 채점·보고 ----------

def main() -> None:
    name = "user" if "--set" in ARGS and ARGS[ARGS.index("--set") + 1:][:1] == ["user"] else "03"
    OUT.mkdir(parents=True, exist_ok=True)
    truth, vision_raw, raw, desc = load_set(name, "--rerun" in ARGS)
    if not truth:
        print("채점할 사진이 없습니다. user_photos/README.md 를 보세요.")
        return

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    seed.load(db, seed.seed_dir())
    dictionary = Dictionary(db)

    def recipes_for(names: list[str]) -> list[str]:
        return [m.recipe.title for m in matcher.find(db, dictionary, names, True, min_rate=0.5, limit=10)]

    rows = []
    for f, t in truth.items():
        # 기준선: 앱과 같은 후처리 (대응표 밖 이름은 미등록 → 재료에서 뺀다)
        vision, unregistered = [], []
        for d in vision_raw[f].get("detected", []):
            ko = d["name"] if HANGUL.search(d["name"]) else to_korean(d["name"])
            if ko is None:
                unregistered.append(d["name"])
            elif key(ko) not in {key(x) for x in vision}:
                vision.append(ko)
        ocr = ocr_ingredients(raw[f]["texts"], dictionary)
        added = list(dict.fromkeys(n for n, _ in ocr if key(n) not in {key(x) for x in vision}))
        combined = vision + added
        rows.append({
            "file": f, "scene": t["scene"], "ocr_sec": raw[f]["sec"], "ocr_texts": len(raw[f]["texts"]),
            "vision_sec": vision_raw[f].get("wall_sec"), "unregistered": unregistered,
            "ocr_found": ocr, "added": added,
            "base": match(vision, t["ingredients"], t["optional"]),
            "ocr": match(combined, t["ingredients"], t["optional"]),
            "recipes": {"truth": recipes_for(t["ingredients"]), "base": recipes_for(vision),
                        "ocr": recipes_for(combined)},
        })

    def pooled(k: str, rs: list[dict]):
        return (sum(len(r[k]["hit"]) for r in rs), sum(len(r[k]["required"]) for r in rs),
                sum(len(r[k]["false_positive"]) for r in rs), sum(len(r[k]["predicted"]) for r in rs))

    def ratio(a: int, b: int) -> str:
        return f"{a}/{b} = {a / b:.0%}" if b else "-"

    groups = [("전체", rows)] + ([("냉장고 사진", [r for r in rows if r["scene"] == "냉장고"])] if name == "03" else [])
    rt = sum(len(r["recipes"]["truth"]) for r in rows)
    lines = [f"# OCR 보조 실험 결과 — {'03 테스트 사진 40장' if name == '03' else f'직접 찍은 사진 {len(rows)}장'} (자동 생성)", "",
             f"비전 기준선: {desc}. OCR: RapidOCR PP-OCRv5 한국어 mobile, 신뢰도 ≥ {MIN_SCORE}.", "",
             "| 방식 | 묶음 | 재현율 | 오인식 | DB 추천 중 정답 재료 추천과 겹침 |", "|---|---|---|---|---|"]
    for k, label in [("base", "비전만 (지금 앱)"), ("ocr", "비전 + OCR")]:
        for gname, rs in groups:
            h, q, fp, p = pooled(k, rs)
            same = sum(len(set(r["recipes"][k]) & set(r["recipes"]["truth"])) for r in rs)
            tot = sum(len(r["recipes"][k]) for r in rs)
            rec = f"{same}/{tot} (정답 재료 추천 {rt}개)" if gname == "전체" else ""
            lines.append(f"| {label} | {gname} | {ratio(h, q)} | {ratio(fp, p)} | {rec} |")
    secs = sorted(r["ocr_sec"] for r in rows)
    lines += ["", f"OCR 처리 시간: 중앙값 {secs[len(secs) // 2]}초, 최대 {secs[-1]}초 (CPU, 첫 장은 모델 로드 포함)",
              f"글자를 하나라도 읽은 사진 {sum(1 for r in rows if r['ocr_texts'])}/{len(rows)}, "
              f"재료로 바뀐 사진 {sum(1 for r in rows if r['ocr_found'])}/{len(rows)}, "
              f"기준선에 새 재료를 더한 사진 {sum(1 for r in rows if r['added'])}/{len(rows)}", "",
              "## OCR이 재료를 더한 사진", "", "| 사진 | 더한 재료 (근거 글자) | 맞음 | 오인식 |", "|---|---|---|---|"]
    for r in rows:
        if r["added"]:
            ev = ", ".join(f"{n}({txt})" for n, txt in r["ocr_found"] if n in r["added"])
            new_hit = sorted(set(r["ocr"]["hit"]) - set(r["base"]["hit"]))
            new_fp = sorted(set(r["ocr"]["false_positive"]) - set(r["base"]["false_positive"]))
            lines.append(f"| {r['file']} | {ev} | {', '.join(new_hit) or '-'} | {', '.join(new_fp) or '-'} |")
    if name == "user":
        lines += ["", "## 사진별 결과", "",
                  "| 사진 | 비전 초 | 정답 | 비전이 찾음 | 놓침 | 오인식 | 미등록 | OCR이 더함 | DB 추천 상위 3 |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            b = r["base"]
            lines.append(f"| {r['file']} | {r['vision_sec']} | {', '.join(b['required'])} | {', '.join(b['hit']) or '-'} | "
                         f"{', '.join(b['missed']) or '-'} | {', '.join(b['false_positive']) or '-'} | "
                         f"{', '.join(r['unregistered']) or '-'} | {', '.join(r['added']) or '-'} | "
                         f"{', '.join(r['recipes']['ocr'][:3]) or '-'} |")
    lines += ["", f"## OCR이 읽은 글자 (신뢰도 ≥ {MIN_SCORE}, 사진별)", ""]
    for r in rows:
        txt = [t for t, s in raw[r["file"]]["texts"] if s >= MIN_SCORE]
        if txt:
            lines.append(f"- {r['file']}: {' / '.join(txt)}")
    stem = "ocr_v1_40" if name == "03" else "ocr_user"
    (OUT / f"{stem}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:4 + 2 + 2 * len(groups) + 3]))


if __name__ == "__main__":
    main()
