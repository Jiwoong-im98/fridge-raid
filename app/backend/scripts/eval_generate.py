"""08 생성 프롬프트 비교: 07 재측정에서 AI 생성이 일어난 재료 조합으로 새 프롬프트를 돌린다.

호스트에서 실행 (백엔드 API·Ollama 가 켜져 있어야 한다):
    cd app/backend
    .venv/Scripts/python -m scripts.eval_generate generate_v2 [--filter] [--model=exaone3.5:2.4b]
    # --filter: 과일·음료 빼고 생성 (앱과 같음), --model: 생성 모델 바꿔 비교 (기본 exaone3.5:7.8b)

기준선(generate_v1)은 다시 만들지 않고 07 때 DB에 저장된 레시피를 API-03 으로 읽는다.
결과: stages/08-improvements/output/generate/<prompt>.json, .md (사람 검토용으로 레시피 전문 포함)
"""

from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
import time
from pathlib import Path

import httpx

from app.config import Settings
from app.schemas.api import Filters
from app.schemas.llm import GeneratedRecipe
from app.services.budget import Budget
from app.services.generator import cooking_ingredients, fill_from_steps, generate
from app.services.ollama_client import OllamaClient

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "stages/07-release/output/quality/release_40.json"
OUT = ROOT / "stages/08-improvements/output/generate"
API = "http://localhost:8000"


def as_generated(d: dict) -> GeneratedRecipe:
    return GeneratedRecipe.model_validate({
        "title": d["title"], "steps": d["steps"], "cook_time_min": d["cook_time_min"],
        "difficulty": d["difficulty"] if d["difficulty"] in ("쉬움", "보통", "어려움") else "보통",
        "servings": d["servings"], "ingredients": [{"name": i["name"], "amount": i["amount"]} for i in d["ingredients"]],
    })


def missing_in_list(r: GeneratedRecipe, names: list[str]) -> list[str]:
    return fill_from_steps(copy.deepcopy(r), names)


def category_lookup(api: httpx.Client):
    """API-06 자동완성으로 재료 분류를 찾는다 (앱과 같은 사전)."""
    cache: dict[str, str | None] = {}

    def of(name: str) -> str | None:
        if name not in cache:
            hits = api.get(f"{API}/api/ingredients", params={"q": name, "limit": 10}).json()
            cache[name] = next((h["category"] for h in hits if h["name"] == name), None)
        return cache[name]
    return of


async def main(prompt: str, use_filter: bool, model: str = "exaone3.5:7.8b") -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    rows = data["results"] if isinstance(data, dict) and "results" in data else data
    cases = [r for r in (rows.values() if isinstance(rows, dict) else rows) if r.get("generated")]
    settings = Settings(text_model=model, generate_prompt=prompt, ollama_base_url=os.environ.get("EVAL_OLLAMA", "http://127.0.0.1:11434"))
    llm = OllamaClient(settings)
    out = []
    with httpx.Client(timeout=30) as api:
        for c in cases:
            names = c["names"]
            gen_names = cooking_ingredients(names, category_lookup(api))[0] if use_filter else names
            base = [as_generated(api.get(f"{API}/api/recipes/{i}").json()) for i in c.get("ai_ids", [])]
            t = time.perf_counter()
            try:
                gen = await generate(llm, settings, ingredients=gen_names, filters=Filters(), count=c["generated"],
                                     budget=Budget(settings.llm_timeout_sec, "recommend"))
                new, err = gen.recipes, None
                filled = gen.filled
            except Exception as e:  # noqa: BLE001 — 측정 기록용
                new, err, filled = [], repr(e), []
            sec = round(time.perf_counter() - t, 1)
            row = {
                "file": c["file"], "ingredients": names, "gen_ingredients": gen_names, "count": c["generated"], "sec": sec, "error": err,
                "v1": [{"title": r.title, "missing_in_list": missing_in_list(r, names)} for r in base],
                "new": [r.model_dump() for r in new], "new_filled": filled,
            }
            out.append(row)
            print(c["file"], sec, "s |", [r.title for r in base], "→", [r.title for r in new], flush=True)
    tag = prompt + ("_filter" if use_filter else "") + ("" if model == "exaone3.5:7.8b" else "_" + model.replace(":", "-"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    v1_n = sum(len(r["v1"]) for r in out)
    v1_miss = sum(1 for r in out for x in r["v1"] if x["missing_in_list"])
    new_n = sum(len(r["new"]) for r in out)
    new_miss = len({f.split(":")[0] for r in out for f in r["new_filled"]})
    secs = sorted(r["sec"] for r in out)
    lines = [
        f"# 생성 프롬프트 비교 — generate_v1(07 저장분) vs {tag}",
        "",
        f"07 재측정에서 AI 생성이 일어난 재료 조합 {len(out)}개. 모델 {model}, 같은 개수 요청."
        + (" 생성 전 과일(레몬·라임 제외)·음료를 뺐다." if use_filter else ""),
        "",
        "| 항목 | generate_v1 | " + tag + " |",
        "|---|---|---|",
        f"| 레시피 수 | {v1_n} | {new_n} |",
        f"| 단계에만 나온 재료가 있는 레시피 | {v1_miss} | {new_miss} (저장 전 코드로 채움) |",
        f"| 요청 시간 중앙값 / 최대 (초) | — | {secs[len(secs) // 2]} / {secs[-1]} |",
        f"| 실패 | — | {sum(1 for r in out if r['error'])} |",
        "",
        "## 조합별 제목",
        "",
        "| 사진 | 재료 | generate_v1 | " + tag + " |",
        "|---|---|---|---|",
    ]
    for r in out:
        lines.append(f"| {r['file']} | {', '.join(r['ingredients'])} | {' / '.join(x['title'] for x in r['v1'])} | "
                     f"{' / '.join(x['title'] for x in r['new']) or r['error']} |")
    lines += ["", f"## {prompt} 레시피 전문 (사람 검토용)", ""]
    for r in out:
        for x in r["new"]:
            ing = ", ".join(f"{i['name']} {i['amount']}" for i in x["ingredients"])
            lines += [f"**{x['title']}** ({r['file']}) — {ing}", ""]
            lines += [f"{k + 1}. {s}" for k, s in enumerate(x["steps"])] + [""]
    (OUT / f"{tag}.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    model = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--model=")), "exaone3.5:7.8b")
    asyncio.run(main(args[0] if args else "generate_v2", "--filter" in sys.argv, model))
