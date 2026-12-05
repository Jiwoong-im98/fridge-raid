"""D-01 텍스트 모델 비교 (03-ai-validation, TRD 3.2·3.3·7.3).

호스트에서 실행한다 (Ollama 는 Windows 네이티브):
    cd app/backend
    .venv/Scripts/python -m scripts.compare_text_models qwen2.5:7b exaone3.5:7.8b qwen3:8b

모델마다 같은 재료 세트 8개로 레시피를 생성하고 다음을 기록한다.
- 시간: 비전 모델 → 텍스트 모델 교체(로드) 시간, 요청별 전체 시간, 생성 속도(토큰/초)
- VRAM: Ollama 가 GPU 에 올린 비율(/api/ps), nvidia-smi 사용량
- 출력 품질: 스키마 통과, 요청 개수 일치, 단계 수 3~15, 허용 밖 재료, 한글 비율
결과: stages/03-ai-validation/output/text-models/<model>.json, summary.md
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx
from pydantic import ValidationError

from app.schemas.llm import GeneratedRecipes

OLLAMA = "http://127.0.0.1:11434"
VISION_MODEL = "qwen2.5vl:3b"
ROOT = Path(__file__).resolve().parents[3]
# RUN_TAG 를 주면 text-models/<tag>/ 에 따로 저장 (설정 조정 재측정용)
RUN_TAG = os.environ.get("RUN_TAG", "")
OUT_DIR = ROOT / "stages/03-ai-validation/output/text-models" / RUN_TAG
PROMPT = (Path(__file__).resolve().parents[1] / "app/prompts/generate_v1.txt").read_text(encoding="utf-8")
PROMPT_VERSION = "generate_v1"

# 기본 양념 (FR-ING-04 의 "소금·간장·식용유 등"을 측정용으로 구체화한 가정값)
SEASONINGS = ["소금", "후추", "설탕", "간장", "식용유", "참기름", "식초", "물", "고춧가루", "다진 마늘"]

CASES = [
    {"id": "c1", "ingredients": ["계란", "대파", "양파"], "count": 3},
    {"id": "c2", "ingredients": ["두부", "애호박", "감자", "양파"], "count": 3},
    {"id": "c3", "ingredients": ["돼지고기", "김치", "두부"], "count": 2},
    {"id": "c4", "ingredients": ["닭가슴살", "브로콜리", "당근"], "count": 3},
    {"id": "c5", "ingredients": ["밥", "계란", "스팸", "김치"], "count": 3},
    {"id": "c6", "ingredients": ["양배추", "베이컨"], "count": 1},
    {"id": "c7", "ingredients": ["소고기", "무", "대파"], "count": 3},
    {"id": "c8", "ingredients": ["토마토", "계란"], "count": 2},
]

OPTIONS = {"temperature": 0.7, "num_ctx": int(os.environ.get("NUM_CTX", "4096"))}  # TRD 3.5
# 서버 쪽 설정은 Ollama 프로세스의 환경 변수라 여기서 바꿀 수 없다. 기록만 남긴다
SERVER_ENV = {k: os.environ.get(k, "") for k in ("OLLAMA_FLASH_ATTENTION", "OLLAMA_KV_CACHE_TYPE")}
TIMEOUT = 180  # 측정용으로 넉넉히. 서비스 예산(60초) 초과 여부는 결과에서 따로 본다
HANGUL = re.compile(r"[가-힣]")
LETTER = re.compile(r"[A-Za-z가-힣一-鿿぀-ヿ]")
CJK = re.compile(r"[一-鿿぀-ヿ]")


def chat(client: httpx.Client, model: str, prompt: str, schema: dict | None, keep_alive: str = "5m") -> dict:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": OPTIONS,
        "keep_alive": keep_alive,
    }
    if schema:
        body["format"] = schema
    if model.startswith("qwen3"):
        body["think"] = False  # 추론 모드 끔: 시간 예산 안에 들어오게
    t0 = time.perf_counter()
    res = client.post(f"{OLLAMA}/api/chat", json=body, timeout=TIMEOUT)
    res.raise_for_status()
    data = res.json()
    data["_wall_sec"] = time.perf_counter() - t0
    return data


def gpu_state(client: httpx.Client, model: str) -> dict:
    ps = client.get(f"{OLLAMA}/api/ps").json().get("models", [])
    m = next((x for x in ps if x["name"] == model or x["model"] == model), None)
    try:
        used = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
    except Exception:  # noqa: BLE001
        used = ""
    if not m:
        return {"loaded": False, "nvidia_smi_used_mib": used}
    return {
        "loaded": True,
        "size_gb": round(m["size"] / 1e9, 2),
        "size_vram_gb": round(m["size_vram"] / 1e9, 2),
        "gpu_ratio": round(m["size_vram"] / m["size"], 3) if m["size"] else None,
        "context_length": m.get("context_length"),
        "nvidia_smi_used_mib": used,
    }


def unload_all(client: httpx.Client) -> None:
    for m in client.get(f"{OLLAMA}/api/ps").json().get("models", []):
        client.post(f"{OLLAMA}/api/generate", json={"model": m["name"], "keep_alive": 0}, timeout=60)


def norm(s: str) -> str:
    return re.sub(r"[\s()·,]", "", s)


def outside_allowed(names: list[str], allowed: list[str]) -> list[str]:
    """허용 재료·기본 양념에 포함되지 않는 재료 이름. 부분 일치를 허용한다 (예: '대파 흰 부분' ⊃ '대파')."""
    allow = [norm(a) for a in allowed]
    bad = []
    for n in names:
        k = norm(n)
        if not any(a in k or (k and k in a) for a in allow):
            bad.append(n)
    return bad


def hangul_ratio(texts: list[str]) -> float:
    joined = "".join(texts)
    letters = LETTER.findall(joined)
    return round(len(HANGUL.findall(joined)) / len(letters), 3) if letters else 0.0


def evaluate(case: dict, content: str) -> dict:
    try:
        parsed = GeneratedRecipes.model_validate_json(content)
    except ValidationError as e:
        return {"schema_ok": False, "error": str(e).splitlines()[0]}
    recipes = parsed.recipes
    allowed = case["ingredients"] + SEASONINGS
    per = []
    for r in recipes:
        bad = outside_allowed([i.name for i in r.ingredients], allowed)
        per.append({
            "title": r.title,
            "steps": len(r.steps),
            "steps_ok": 3 <= len(r.steps) <= 15,
            "outside": bad,
            "uses_main": any(norm(i) in norm(" ".join(x.name for x in r.ingredients)) for i in case["ingredients"]),
        })
    texts = [r.title for r in recipes] + [s for r in recipes for s in r.steps] + [i.name for r in recipes for i in r.ingredients]
    return {
        "schema_ok": True,
        "count": len(recipes),
        "count_ok": len(recipes) == case["count"],
        "steps_ok": all(p["steps_ok"] for p in per),
        "recipes_with_outside": sum(1 for p in per if p["outside"]),
        "uses_main_ok": all(p["uses_main"] for p in per),
        "hangul_ratio": hangul_ratio(texts),
        "has_cjk": bool(CJK.search(content)),  # 중국어·일본어 글자 섞임 (qwen2.5 에서 발견)
        "recipes": per,
    }


def run_model(client: httpx.Client, model: str) -> dict:
    schema = GeneratedRecipes.model_json_schema()
    unload_all(client)
    # 실제 흐름 재현: 비전 모델이 올라가 있는 상태에서 텍스트 모델을 부른다 (TD-03 교대 로드)
    chat(client, VISION_MODEL, "안녕", None, keep_alive="5m")
    results = []
    for i, case in enumerate(CASES):
        prompt = PROMPT.format(
            count=case["count"],
            ingredients=", ".join(case["ingredients"]),
            seasonings=", ".join(SEASONINGS),
            filters="없음",
        )
        try:
            data = chat(client, model, prompt, schema)
        except Exception as e:  # noqa: BLE001
            results.append({"case": case["id"], "error": repr(e)})
            continue
        ns = 1e9
        timing = {
            "wall_sec": round(data["_wall_sec"], 2),
            "load_sec": round(data.get("load_duration", 0) / ns, 2),
            "prompt_tokens": data.get("prompt_eval_count"),
            "eval_tokens": data.get("eval_count"),
            "tokens_per_sec": round(data["eval_count"] / (data["eval_duration"] / ns), 1) if data.get("eval_duration") else None,
        }
        row = {"case": case["id"], "first_after_vision": i == 0, **timing, **evaluate(case, data["message"]["content"]),
               "raw": data["message"]["content"]}
        if i == 0:
            row["gpu"] = gpu_state(client, model)
        results.append(row)
        print(f"  {model} {case['id']}: {timing['wall_sec']}s, {timing['tokens_per_sec']} tok/s, "
              f"schema={row.get('schema_ok')} count_ok={row.get('count_ok')}", flush=True)
    unload_all(client)
    return {"model": model, "prompt_version": PROMPT_VERSION, "options": OPTIONS, "server_env": SERVER_ENV, "seasonings": SEASONINGS, "results": results}


def summarize(all_runs: list[dict]) -> str:
    lines = [
        "# D-01 텍스트 모델 비교 — 자동 측정 요약",
        "",
        f"프롬프트 `{PROMPT_VERSION}`, options {OPTIONS}, 서버 {SERVER_ENV}, 재료 세트 {len(CASES)}개. "
        "생성 품질(맛·조리 가능성)은 이 표가 아니라 `review.md`에서 사람이 판단한다.",
        "",
        "| 모델 | 교체 로드(초) | 요청 시간 평균 / 최대(초) | 60초 초과 | 생성 속도 평균(tok/s) | GPU 적재 비율 | nvidia-smi(MiB) | 스키마 통과 | 개수 일치 | 단계 수 정상 | 허용 밖 재료 레시피 | 한글 비율 | 한자 섞임 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for run in all_runs:
        rs = [r for r in run["results"] if "wall_sec" in r]
        if not rs:
            lines.append(f"| {run['model']} | 실패 | | | | | | | | | | |")
            continue
        first = rs[0]
        gpu = first.get("gpu", {})
        walls = [r["wall_sec"] for r in rs]
        tps = [r["tokens_per_sec"] for r in rs if r.get("tokens_per_sec")]
        ok = [r for r in rs if r.get("schema_ok")]
        total_recipes = sum(r["count"] for r in ok)
        lines.append(
            f"| {run['model']} | {first['load_sec']} | {sum(walls)/len(walls):.1f} / {max(walls):.1f} | "
            f"{sum(w > 60 for w in walls)}/{len(walls)} | {sum(tps)/len(tps):.1f} | {gpu.get('gpu_ratio')} ({gpu.get('size_vram_gb')}/{gpu.get('size_gb')}GB) | "
            f"{gpu.get('nvidia_smi_used_mib')} | {len(ok)}/{len(rs)} | {sum(r['count_ok'] for r in ok)}/{len(ok)} | "
            f"{sum(r['steps_ok'] for r in ok)}/{len(ok)} | {sum(r['recipes_with_outside'] for r in ok)}/{total_recipes} | "
            f"{sum(r['hangul_ratio'] for r in ok)/len(ok) if ok else 0:.2f} | {sum(r.get('has_cjk', False) for r in ok)}/{len(ok)} |"
        )
    return "\n".join(lines) + "\n"


def resummarize() -> None:
    """저장된 결과 JSON 을 현재 평가 기준으로 다시 채점해 summary.md 를 만든다 (재실행 없이)."""
    runs = []
    for f in sorted(OUT_DIR.glob("*.json")):
        run = json.loads(f.read_text(encoding="utf-8"))
        case_by_id = {c["id"]: c for c in CASES}
        for r in run["results"]:
            if "raw" in r:
                r.update(evaluate(case_by_id[r["case"]], r["raw"]))
        f.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
        runs.append(run)
    (OUT_DIR / "summary.md").write_text(summarize(runs), encoding="utf-8")
    print(summarize(runs))


def main() -> None:
    if sys.argv[1:] == ["--resummarize"]:
        resummarize()
        return
    models = sys.argv[1:]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    runs = []
    with httpx.Client() as client:
        for m in models:
            print(f"== {m}", flush=True)
            run = run_model(client, m)
            runs.append(run)
            (OUT_DIR / f"{m.replace(':', '_')}.json").write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT_DIR / "summary.md").write_text(summarize(runs), encoding="utf-8")
    print(summarize(runs))


if __name__ == "__main__":
    main()
