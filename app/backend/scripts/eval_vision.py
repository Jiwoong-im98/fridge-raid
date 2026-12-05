"""AI-01 재료 인식 측정 (03-ai-validation, PRD 5.6, D-06).

호스트에서 실행:
    cd app/backend
    .venv/Scripts/python -m scripts.eval_vision [모델=qwen2.5vl:3b] [프롬프트=recognize_v1]

입력: stages/03-ai-validation/references/photos/*.jpg, ground_truth.csv
출력: stages/03-ai-validation/output/vision/<model>.json, summary.md
- 재현율: 정답(ingredients) 중 인식한 비율 (G-2 목표 70%)
- 오인식: 인식 결과 중 정답·허용(optional) 어디에도 없는 비율 (PRD 5.6 목표 20% 이하)
- 시간: 첫 요청(모델 로드 포함), 나머지 요청 p50·p90
"""

from __future__ import annotations

import base64
import csv
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

import httpx
from pydantic import ValidationError

from app.schemas.llm import DetectedIngredients
from app.services.en_ko import to_korean
from scripts.compare_text_models import gpu_state, unload_all

OLLAMA = "http://127.0.0.1:11434"
ROOT = Path(__file__).resolve().parents[3]
REF = ROOT / "stages/03-ai-validation/references"
OUT_DIR = ROOT / "stages/03-ai-validation/output/vision"
PROMPT_DIR = Path(__file__).resolve().parents[1] / "app/prompts"
PROMPT_VERSION = sys.argv[2] if len(sys.argv) > 2 else "recognize_v1"
PROMPT = (PROMPT_DIR / f"{PROMPT_VERSION}.txt").read_text(encoding="utf-8")
OPTIONS = {"temperature": 0, "num_ctx": 4096}  # TRD 3.5

# 측정용 동의어 묶음. 같은 묶음 안의 이름은 같은 재료로 본다 (서비스의 재료 사전 aliases 초안).
SYNONYMS = [
    ["토마토", "방울토마토", "체리토마토"],
    ["파프리카", "피망"],
    ["양파", "적양파", "자색양파"],
    ["대파", "쪽파", "파", "실파"],
    ["애호박", "주키니", "돼지호박"],
    ["호박", "단호박", "늙은호박", "둥근호박"],
    ["무", "래디시", "적환무", "순무", "알타리무"],
    ["계란", "달걀", "수란"],
    ["양상추", "상추", "로메인", "로메인상추"],
    ["고추", "풋고추", "청양고추", "꽈리고추"],
    ["그린빈", "껍질콩", "깍지콩"],
    ["완두콩", "스냅피", "완두"],
    ["빵", "식빵", "바게트", "토스트"],
    ["가재", "민물가재", "크레이피시", "랍스터"],
    ["돼지고기", "고기", "닭고기", "소고기"],
    ["양배추"],  # '배추' 묶음보다 먼저 와야 부분 일치로 섞이지 않는다
    ["배추", "알배추", "알배기배추"],
]
HANGUL = re.compile(r"[가-힣]")


def canon(name: str) -> str:
    k = re.sub(r"[\s()·,]", "", name)
    for group in SYNONYMS:  # 1) 정확히 일치
        if k in group:
            return group[0]
    for group in SYNONYMS:  # 2) 부분 일치 ('빨간파프리카' → 파프리카). 한 글자 이름은 제외 ('파'⊂'파슬리', '무'⊂'무화과')
        if any(len(g) >= 2 and g in k for g in group):
            return group[0]
    return k


def match(pred: list[str], required: list[str], optional: list[str]) -> dict:
    req = {canon(x) for x in required}
    allowed = req | {canon(x) for x in optional}
    p = {canon(x) for x in pred}
    hit = req & p
    false_pos = sorted(p - allowed)
    return {
        "required": sorted(req),
        "predicted": sorted(p),
        "hit": sorted(hit),
        "missed": sorted(req - p),
        "false_positive": false_pos,
        "recall": round(len(hit) / len(req), 3) if req else None,
        "fp_rate": round(len(false_pos) / len(p), 3) if p else 0.0,
    }


def load_truth() -> list[dict]:
    rows = list(csv.DictReader(open(REF / "ground_truth.csv", encoding="utf-8")))
    for r in rows:
        r["ingredients"] = [x for x in r["ingredients"].split(";") if x]
        r["optional"] = [x for x in r["optional"].split(";") if x]
    # 세트 구분: manifest.csv origin 의 출처 (open-images = 1차 임시 세트, openverse = 2차 냉장고·한국 재료 세트)
    origin = {m["file"]: m["origin"].split("/")[0] for m in csv.DictReader(open(REF / "manifest.csv", encoding="utf-8"))}
    for r in rows:
        r["set"] = origin.get(r["file"], "?")
    return rows


def run(model: str) -> dict:
    schema = DetectedIngredients.model_json_schema()
    truth = load_truth()
    results = []
    with httpx.Client() as client:
        unload_all(client)
        for i, t in enumerate(truth):
            img = base64.b64encode((REF / "photos" / t["file"]).read_bytes()).decode()
            body = {
                "model": model, "stream": False, "format": schema, "options": OPTIONS, "keep_alive": "5m",
                "messages": [{"role": "user", "content": PROMPT, "images": [img]}],
            }
            t0 = time.perf_counter()
            try:
                res = client.post(f"{OLLAMA}/api/chat", json=body, timeout=180)
                res.raise_for_status()
            except Exception as e:  # noqa: BLE001
                results.append({"file": t["file"], "error": repr(e)})
                continue
            wall = time.perf_counter() - t0
            data = res.json()
            content = data["message"]["content"]
            row = {"file": t["file"], "scene": t["scene"], "set": t["set"], "wall_sec": round(wall, 2),
                   "load_sec": round(data.get("load_duration", 0) / 1e9, 2), "eval_tokens": data.get("eval_count")}
            try:
                parsed = DetectedIngredients.model_validate_json(content)
                raw_names = [x.name for x in parsed.ingredients]
                # 영어 이름은 영한 대응표로 바꾼다 (TRD 7.2 후처리). 표에 없으면 원래 이름 그대로 → 오인식으로 집계
                names = [to_korean(n) or n for n in raw_names]
                row.update(schema_ok=True, detected=[x.model_dump() for x in parsed.ingredients],
                           non_korean=[n for n in raw_names if not HANGUL.search(n) and to_korean(n) is None],
                           **match(names, t["ingredients"], t["optional"]))
            except ValidationError as e:
                row.update(schema_ok=False, error=str(e).splitlines()[0], raw=content)
            if i == 0:
                row["gpu"] = gpu_state(client, model)
            results.append(row)
            print(f"  {t['file']}: {row['wall_sec']}s recall={row.get('recall')} fp={row.get('false_positive')} missed={row.get('missed')}", flush=True)
        unload_all(client)
    return {"model": model, "prompt_version": PROMPT_VERSION, "options": OPTIONS, "results": results}


def pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def summarize(run_: dict) -> str:
    rs = [r for r in run_["results"] if r.get("schema_ok")]
    allr = run_["results"]
    first = allr[0] if allr else {}
    walls = [r["wall_sec"] for r in allr[1:] if "wall_sec" in r]
    req = sum(len(r["required"]) for r in rs)
    hit = sum(len(r["hit"]) for r in rs)
    pred = sum(len(r["predicted"]) for r in rs)
    fp = sum(len(r["false_positive"]) for r in rs)
    gpu = first.get("gpu", {})
    lines = [
        f"# AI-01 재료 인식 측정 — `{run_['model']}`",
        "",
        f"프롬프트 `{run_['prompt_version']}`, options {run_['options']}, 사진 {len(allr)}장 (`references/photos`, 출처·라이선스는 `references/manifest.csv`).",
        "",
        "| 항목 | 값 | 기준 |",
        "|---|---|---|",
        f"| 스키마 통과 | {len(rs)}/{len(allr)} | G-4 95% |",
        f"| 재현율 (전체 합산) | {hit}/{req} = {hit / req:.0%} | G-2 70% 이상 |" if req else "| 재현율 | - | |",
        f"| 오인식 비율 (전체 합산) | {fp}/{pred} = {fp / pred:.0%} | PRD 5.6 20% 이하 |" if pred else "| 오인식 | - | |",
        f"| 첫 요청 (모델 로드 포함) | {first.get('wall_sec')}초 (로드 {first.get('load_sec')}초) | |",
        f"| 이후 요청 p50 / p90 | {pct(walls, .5):.1f} / {pct(walls, .9):.1f}초 | TRD 4.2 예산 8~12초 |",
        f"| GPU 적재 | {gpu.get('gpu_ratio')} ({gpu.get('size_vram_gb')}/{gpu.get('size_gb')}GB), nvidia-smi {gpu.get('nvidia_smi_used_mib')}MiB | 6GB |",
        "",
        "## 장면별 재현율",
        "| 장면 | 사진 | 재현율 |",
        "|---|---|---|",
    ]
    for scene in sorted({r["scene"] for r in rs}):
        s = [r for r in rs if r["scene"] == scene]
        q = sum(len(r["required"]) for r in s)
        h = sum(len(r["hit"]) for r in s)
        lines.append(f"| {scene} | {len(s)} | {h}/{q} = {h / q:.0%} |")
    lines += ["", "## 세트별", "| 세트 | 사진 | 재현율 | 오인식 |", "|---|---|---|---|"]
    for set_ in sorted({r.get("set", "?") for r in rs}):
        s = [r for r in rs if r.get("set", "?") == set_]
        q = sum(len(r["required"]) for r in s); h = sum(len(r["hit"]) for r in s)
        pr = sum(len(r["predicted"]) for r in s); f = sum(len(r["false_positive"]) for r in s)
        lines.append(f"| {set_} | {len(s)} | {h}/{q} = {h / q:.0%} | {f}/{pr} = {f / pr if pr else 0:.0%} |")
    lines += ["", "## 사진별", "| 사진 | 시간(초) | 재현율 | 놓친 재료 | 오인식 | 대응표에 없는 영어 이름 |", "|---|---|---|---|---|---|"]
    for r in allr:
        if not r.get("schema_ok"):
            lines.append(f"| {r['file']} | {r.get('wall_sec', '-')} | 실패 | {r.get('error', '')[:60]} | | |")
            continue
        lines.append(f"| {r['file']} | {r['wall_sec']} | {r['recall']:.0%} | {', '.join(r['missed'])} | "
                     f"{', '.join(r['false_positive'])} | {', '.join(r['non_korean'])} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    model = sys.argv[1] if len(sys.argv) > 1 else "qwen2.5vl:3b"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = run(model)
    tag = os.environ.get("RUN_TAG", "")  # 다른 사진 세트로 잴 때 이전 결과를 덮어쓰지 않게
    stem = f"{model.replace(':', '_')}_{PROMPT_VERSION}" + (f"_{tag}" if tag else "")
    (OUT_DIR / f"{stem}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    md = summarize(r)
    (OUT_DIR / f"{stem}.md").write_text(md, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
