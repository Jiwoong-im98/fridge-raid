"""07 PRD 8.2 재측정: 실제 앱 API 로 03 테스트 사진 40장 전체 흐름을 잰다.

1단계 인식: 40장을 API-01 에 보낸다 → 재현율·오인식(03 과 같은 채점), 인식 시간, JSON 재시도
2단계 추천: 인식된 재료(사용자가 고치지 않았다고 가정)로 API-02 → 결과 개수(G-3, AC-06), 생성 여부,
           사진 → 결과 시간(G-1 = 인식 + 추천, 사용자 확인 시간 제외)
두 단계를 나누는 이유: 사진마다 비전·텍스트 모델을 번갈아 올리면 GPU 교체 시간이 섞인다 (TD-03).
                     실제 사용에서는 사용자가 재료를 확인하는 동안 텍스트 모델을 미리 올린다 (D-08).

전제: docker compose 스택(8000)과 Ollama 가 떠 있다. 측정 중에는 미리 불러오기를 끈다
      (docker compose -f docker-compose.yml -f <scratch>/measure.yml up -d backend).
실행: cd app/backend && .venv/Scripts/python.exe -m scripts.eval_release [--only-recommend]
결과: stages/07-release/output/quality/release_40.json·.md
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import httpx

ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]  # eval_vision 은 import 때 argv[2] 를 프롬프트 이름으로 읽는다

from scripts.eval_vision import REF, load_truth, match  # noqa: E402

API = "http://localhost:8000/api"
ROOT = Path(__file__).resolve().parents[3]
# --out <저장소 기준 폴더> 로 결과 위치를 바꾼다 (08 재측정은 stages/08-improvements/output/quality)
OUT = ROOT / next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--out" and i + 1 < len(ARGS)), "stages/07-release/output/quality")
RAW = OUT / "release_40.json"
TIMEOUT = 90  # 서버 예산 60초 + 여유


def pct(values: list[float], q: float) -> float:
    v = sorted(values)
    if not v:
        return float("nan")
    k = (len(v) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def step_recognize(client: httpx.Client, truth: list[dict]) -> dict:
    rows = {}
    for t in truth:
        path = REF / "photos" / t["file"]
        t0 = time.perf_counter()
        res = client.post(f"{API}/analyze", files={"image": (t["file"], path.read_bytes(), "image/jpeg")}, timeout=TIMEOUT)
        sec = round(time.perf_counter() - t0, 2)
        row = {"file": t["file"], "scene": t["scene"], "analyze_status": res.status_code, "analyze_sec": sec}
        body = res.json()
        if res.status_code == 200:
            names = [i["name"] for i in body["ingredients"]]
            row.update(analysis_id=body["analysis_id"], names=names, unregistered=body["unregistered"],
                       **match(names, t["ingredients"], t["optional"]))
        else:
            row["error"] = body.get("error")
        rows[t["file"]] = row
        print(f"  인식 {t['file']}: {sec}s {row.get('names', row.get('error'))}", flush=True)
    return rows


def step_recommend(client: httpx.Client, rows: dict) -> None:
    for row in rows.values():
        if row.get("analyze_status") != 200 or not row["names"]:
            row["recommend_skipped"] = "인식 실패 또는 재료 0개 (화면에서 추천 버튼 비활성, AC-05)"
            continue
        t0 = time.perf_counter()
        res = client.post(f"{API}/recipes/recommend", timeout=TIMEOUT, json={
            "analysis_id": row["analysis_id"], "ingredients": row["names"], "basic_seasoning_on": True})
        sec = round(time.perf_counter() - t0, 2)
        body = res.json()
        row.update(recommend_status=res.status_code, recommend_sec=sec)
        if res.status_code == 200:
            recs = body["recommendations"]
            row.update(n_results=len(recs), db_count=body.get("db_count"), generated=body["generated_count"],
                       generation_error=body.get("generation_error"),
                       top3=[f"{r['title']}({'AI' if r['source'] == 'ai' else 'DB'} {round(r['match_rate'] * 100)}%)"
                             for r in recs[:3]],
                       ai_ids=[r["recipe_id"] for r in recs if r["source"] == "ai"])
        else:
            row["recommend_error"] = body.get("error")
        print(f"  추천 {row['file']}: {sec}s {row.get('top3', row.get('recommend_error'))}", flush=True)


def report(rows: dict) -> str:
    r = list(rows.values())
    ok = [x for x in r if x.get("analyze_status") == 200]
    hit = sum(len(x["hit"]) for x in ok)
    req = sum(len(x["required"]) for x in ok)
    fp = sum(len(x["false_positive"]) for x in ok)
    pred = sum(len(x["predicted"]) for x in ok)
    an = [x["analyze_sec"] for x in ok]
    rec = [x for x in r if x.get("recommend_status") == 200]
    rec_sec = [x["recommend_sec"] for x in rec]
    total = [x["analyze_sec"] + x["recommend_sec"] for x in rec]
    total_db = [x["analyze_sec"] + x["recommend_sec"] for x in rec if not x["generated"]]
    total_gen = [x["analyze_sec"] + x["recommend_sec"] for x in rec if x["generated"]]
    ge3 = sum(1 for x in rec if x["n_results"] >= 3)
    gen_ok = [x for x in rec if x["generated"] or x.get("generation_error")]
    f = lambda v: f"{statistics.median(v):.1f} / {pct(v, 0.9):.1f}" if v else "-"  # noqa: E731
    lines = [
        "# 07 PRD 8.2 재측정 — 실제 앱 API, 03 테스트 사진 40장 (자동 생성)", "",
        "인식 → (재료를 고치지 않고) 추천. 두 단계를 나눠 돌려 모델 교체 시간을 뺐다. 시간은 초, '중앙값 / p90'.", "",
        "| 항목 | 값 |", "|---|---|",
        f"| 인식 성공 | {len(ok)}/{len(r)} |",
        f"| 재현율 | {hit}/{req} = {hit / req:.0%} |" if req else "| 재현율 | - |",
        f"| 오인식 | {fp}/{pred} = {fp / pred:.0%} |" if pred else "| 오인식 | - |",
        f"| 인식 시간 | {f(an)} |",
        f"| 추천 요청 | {len(rec)}건 (재료 0개로 건너뜀 {sum(1 for x in r if x.get('recommend_skipped'))}건) |",
        f"| 추천 시간 | {f(rec_sec)} |",
        f"| 사진 → 결과 (전체) | {f(total)} |",
        f"| 사진 → 결과 (DB만, {len(total_db)}건) | {f(total_db)} |",
        f"| 사진 → 결과 (AI 생성 포함, {len(total_gen)}건) | {f(total_gen)} |",
        f"| 결과 3개 이상 (G-3) | {ge3}/{len(rec)} |",
        f"| AI 생성을 부른 요청 | {len(gen_ok)}건, 생성 실패 {sum(1 for x in gen_ok if x.get('generation_error'))}건 |",
        "", "## 사진별", "",
        "| 사진 | 인식 초 | 찾음 | 놓침 | 오인식 | 추천 초 | 결과 (DB/생성) | 상위 3 |", "|---|---|---|---|---|---|---|---|",
    ]
    for x in r:
        lines.append(
            f"| {x['file']} | {x['analyze_sec']} | {', '.join(x.get('hit', [])) or '-'} | {', '.join(x.get('missed', [])) or '-'} | "
            f"{', '.join(x.get('false_positive', [])) or '-'} | {x.get('recommend_sec', '-')} | "
            f"{x.get('n_results', '-')} ({x.get('db_count', '-')}/{x.get('generated', '-')}) | {', '.join(x.get('top3', [])) or x.get('recommend_skipped', '-')} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    truth = load_truth()
    with httpx.Client() as client:
        if "--only-recommend" in ARGS and RAW.exists():
            rows = json.loads(RAW.read_text(encoding="utf-8"))
        else:
            rows = step_recognize(client, truth)
            RAW.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        step_recommend(client, rows)
    RAW.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    md = report(rows)
    (OUT / "release_40.md").write_text(md, encoding="utf-8")
    print(md[:1500])


if __name__ == "__main__":
    main()
