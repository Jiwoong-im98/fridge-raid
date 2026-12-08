"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect, useRef, useState } from "react";

import LoadState from "@/components/LoadState";
import { AiNotice, BottomBar, PrimaryButton, RecipePhoto, ScreenHeader, SecondaryButton, SourceBadge } from "@/components/ui";
import { ApiError, CANCELLED, getRecipe, type Recommendation, type RecommendResponse } from "@/lib/api";
import { continueGeneration } from "@/lib/generation";
import { NO_FILTER, passes, saveSession, type ResultFilter } from "@/lib/session";
import { useAnalysis } from "@/lib/useAnalysis";

/** SCR-04 추천 결과 */
export default function ResultsScreen({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { loaded, reload } = useAnalysis(id, "result");
  const back = () => router.push(`/analyses/${id}`);

  // 추천 결과가 아직 없으면(재료 확인 단계) SCR-03 으로 보낸다
  const noResult = loaded.kind === "ready" && !loaded.session.result;
  useEffect(() => {
    if (noResult) router.replace(`/analyses/${id}`);
  }, [noResult, id, router]);

  const session = loaded.kind === "ready" ? loaded.session : null;
  const [fresh, setFresh] = useState<RecommendResponse | null>(null);
  const result = fresh ?? session?.result;
  const recs = result?.recommendations ?? [];
  const pending = !!result?.generation_pending;

  // FR-REC-06: 받은 결과를 화면에서 거른다 (재요청 없음)
  const [picked, setPicked] = useState<ResultFilter | null>(null);
  const filter = picked ?? session?.resultFilter ?? NO_FILTER;
  const setFilter = (f: ResultFilter) => {
    setPicked(f);
    saveSession(id, { resultFilter: f });
  };
  const shown = recs.filter((r) => passes(filter, r));

  // 08: 저장된 레시피를 먼저 보여 주고, 부족분은 여기서 AI 로 채운다
  useEffect(() => {
    if (!pending) return;
    let alive = true;
    continueGeneration(id)?.then((r) => {
      if (alive) setFresh(r);
    });
    return () => {
      alive = false;
    };
  }, [pending, id]);

  return (
    <main className="flex flex-1 flex-col">
      <ScreenHeader
        title="추천 레시피"
        onBack={back}
        aside={session ? `재료 ${session.chips.length}개 기준` : undefined}
      />

      {loaded.kind !== "ready" ? (
        <LoadState loaded={loaded} onReload={reload} />
      ) : !result ? null : recs.length === 0 && !pending ? (
        <>
          <div className="flex flex-1 items-center px-4 py-10">
            <section className="w-full rounded-xl border border-zinc-200 bg-zinc-50 p-6 text-center">
              <h2 className="text-lg font-bold">추천할 레시피를 찾지 못했어요</h2>
              <p className="mt-2 text-sm text-zinc-600">
                재료가 너무 적거나 AI 생성에 실패했어요.
                <br />
                재료를 더 추가하거나 고쳐서 다시 추천받아 보세요.
              </p>
            </section>
          </div>
          <BottomBar>
            <PrimaryButton onClick={back}>재료 수정하기</PrimaryButton>
          </BottomBar>
        </>
      ) : (
        <>
          <div className="flex flex-col gap-3 px-4 py-5">
            <FilterBar filter={filter} onChange={setFilter} />
            <p className="text-sm text-zinc-500">
              {shown.length === recs.length ? "" : `${recs.length}개 중 ${shown.length}개 · `}일치율 → 부족 재료 수 → 조리 시간 순
            </p>
            {shown.length === 0 && recs.length > 0 ? (
              <section className="rounded-xl border border-zinc-200 bg-zinc-50 p-5 text-center">
                <h2 className="font-bold">조건에 맞는 레시피가 없어요</h2>
                <button
                  type="button"
                  onClick={() => setFilter(NO_FILTER)}
                  className="mt-3 rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm font-medium"
                >
                  필터 해제
                </button>
              </section>
            ) : null}
            <ol className="flex flex-col gap-3">
              {shown.map((r) => (
                <li key={r.recipe_id}>
                  <RecipeCard id={id} r={r} />
                </li>
              ))}
            </ol>
            {pending ? <GeneratingCard count={result.shortfall} /> : null}
            {result.shortfall > 0 && !pending ? (
              <p role="status" className="text-sm text-zinc-600">
                {result.generation_error
                  ? `AI 레시피 생성에 실패해서 저장된 레시피 ${recs.length}개만 보여 드려요. 잠시 뒤 '재료 다시 고르기'에서 다시 추천받을 수 있어요.`
                  : `레시피를 ${recs.length}개만 찾았어요. 재료를 더 추가하면 더 많이 추천받을 수 있어요.`}
              </p>
            ) : null}
            {recs.some((r) => r.source === "ai") ? <AiNotice /> : null}
          </div>
          <BottomBar>
            <SecondaryButton onClick={back}>‹ 재료 다시 고르기</SecondaryButton>
            <SecondaryButton onClick={() => router.push("/recipes")}>레시피 둘러보기</SecondaryButton>
          </BottomBar>
        </>
      )}
    </main>
  );
}

const TIME_OPTIONS: { v: ResultFilter["maxTime"]; label: string }[] = [
  { v: 0, label: "전체" },
  { v: 20, label: "20분 이하" },
  { v: 30, label: "30분 이하" },
];
const LEVEL_OPTIONS: { v: ResultFilter["difficulty"]; label: string }[] = [
  { v: "", label: "전체" },
  { v: "쉬움", label: "쉬움" },
  { v: "보통", label: "보통" },
  { v: "어려움", label: "어려움" },
];
const SERVING_OPTIONS: { v: ResultFilter["servings"]; label: string }[] = [
  { v: 0, label: "전체" },
  { v: 1, label: "1인분" },
  { v: 2, label: "2인분 이상" },
];

/** SCR-04 필터 (FR-REC-06, P1). 조리 시간·난이도·인분 칩, 그룹마다 하나씩 고른다 */
function FilterBar({ filter, onChange }: { filter: ResultFilter; onChange: (f: ResultFilter) => void }) {
  const group = <K extends keyof ResultFilter>(key: K, title: string, options: { v: ResultFilter[K]; label: string }[]) => (
    <div role="group" aria-label={title} className="flex items-center gap-1.5 overflow-x-auto">
      <span className="w-14 shrink-0 text-xs text-zinc-500">{title}</span>
      {options.map((o) => {
        const on = filter[key] === o.v;
        return (
          <button
            key={o.label}
            type="button"
            aria-pressed={on}
            onClick={() => onChange({ ...filter, [key]: o.v })}
            className={`shrink-0 rounded-full border px-2.5 py-0.5 text-sm ${
              on ? "border-orange-500 bg-orange-500 text-white" : "border-zinc-300 bg-white text-zinc-700"
            }`}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
  return (
    <div className="flex flex-col gap-1.5 rounded-xl border border-zinc-200 p-3">
      {group("maxTime", "조리 시간", TIME_OPTIONS)}
      {group("difficulty", "난이도", LEVEL_OPTIONS)}
      {group("servings", "인분", SERVING_OPTIONS)}
    </div>
  );
}

/** AI 가 부족분을 만드는 동안 목록 아래에 두는 자리 (08) */
function GeneratingCard({ count }: { count: number }) {
  const [start] = useState(() => Date.now());
  const [now, setNow] = useState(start);
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  return (
    <div role="status" className="flex items-center gap-3 rounded-xl border border-dashed border-orange-300 bg-orange-50 p-4">
      <span aria-hidden className="h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-orange-300 border-t-orange-600" />
      <div>
        <p className="font-semibold text-orange-900">
          AI가 레시피 {count}개를 더 만들고 있어요 · {Math.floor((now - start) / 1000)}초
        </p>
        <p className="text-sm text-orange-800">보통 20~30초 걸려요. 그동안 위 레시피를 먼저 봐도 돼요.</p>
      </div>
    </div>
  );
}

type Steps = { kind: "loading" } | { kind: "ready"; steps: string[] } | { kind: "error"; message: string };

/** 카드 윗부분을 누르면 조리 방법을 그 자리에서 펼친다 (08). 단계는 처음 펼칠 때 API-03 으로 받는다 */
function RecipeCard({ id, r }: { id: string; r: Recommendation }) {
  const pct = Math.round(r.match_rate * 100);
  const [open, setOpen] = useState(false);
  const [steps, setSteps] = useState<Steps | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const panelId = `recipe-${r.recipe_id}-steps`;

  useEffect(() => () => abortRef.current?.abort(), []);

  const load = () => {
    abortRef.current?.abort();
    const ac = new AbortController();
    abortRef.current = ac;
    setSteps({ kind: "loading" });
    getRecipe(r.recipe_id, id, ac.signal)
      .then((d) => setSteps({ kind: "ready", steps: d.steps }))
      .catch((e) => {
        if (e instanceof ApiError && e.code === CANCELLED) return;
        setSteps({ kind: "error", message: e instanceof ApiError ? e.message : "조리 방법을 불러오지 못했어요" });
      });
  };

  const toggle = () => {
    const next = !open;
    setOpen(next);
    if (next && (steps === null || steps.kind === "error")) load();
  };

  return (
    <article
      className={`rounded-xl border p-4 transition ${open ? "border-orange-300 shadow-sm" : "border-zinc-200"}`}
    >
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={toggle}
        className="block w-full text-left focus-visible:outline-2 focus-visible:outline-orange-600"
      >
        <div className="flex items-start gap-3">
          <RecipePhoto src={r.image_url} alt="" className="h-16 w-16 shrink-0 rounded-lg" />
          <div className="flex flex-1 items-start justify-between gap-2">
            <h2 className="text-lg font-bold">{r.title}</h2>
            <SourceBadge source={r.source} />
          </div>
        </div>
        <div className="mt-2 flex items-center gap-3">
          <div
            role="meter"
            aria-label="일치율"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={pct}
            className="h-2 flex-1 overflow-hidden rounded-full bg-zinc-200"
          >
            <div className="h-full rounded-full bg-orange-500" style={{ width: `${pct}%` }} />
          </div>
          <span className="w-24 text-right text-sm font-semibold">일치율 {pct}%</span>
        </div>
        <p className="mt-2 text-sm text-zinc-600">
          {r.cook_time_min}분 · {r.difficulty} · {r.servings}인분
        </p>
        <p className="mt-2 flex flex-wrap items-center gap-2 text-sm">
          {r.missing.length === 0 ? (
            <span className="rounded bg-green-100 px-2 py-0.5 text-green-800">✓ 부족 재료 없음</span>
          ) : (
            <>
              <span className="rounded bg-red-100 px-2 py-0.5 text-red-800">✕ 부족 재료 {r.missing.length}개</span>
              <span className="text-zinc-700">{r.missing.join(", ")}</span>
            </>
          )}
        </p>
        <p className="mt-3 text-sm font-medium text-orange-700">{open ? "조리 방법 접기 ▴" : "조리 방법 보기 ▾"}</p>
      </button>

      {open ? (
        <div id={panelId} className="mt-3 border-t border-zinc-200 pt-3">
          {steps === null || steps.kind === "loading" ? (
            <p role="status" className="text-sm text-zinc-500">
              조리 방법을 불러오는 중이에요…
            </p>
          ) : steps.kind === "error" ? (
            <div role="alert" className="flex items-center justify-between gap-2 text-sm">
              <span className="text-red-700">{steps.message}</span>
              <button type="button" onClick={load} className="shrink-0 rounded border border-zinc-300 px-2 py-1">
                다시 시도
              </button>
            </div>
          ) : (
            <ol className="flex flex-col gap-2 text-sm">
              {steps.steps.map((s, i) => (
                <li key={i} className="flex gap-2">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-zinc-800 text-xs text-white">
                    {i + 1}
                  </span>
                  <span>{s}</span>
                </li>
              ))}
            </ol>
          )}
          <Link
            href={`/analyses/${id}/recipes/${r.recipe_id}`}
            className="mt-3 inline-block text-sm font-medium text-zinc-700 underline underline-offset-2"
          >
            재료와 자세히 보기 ›
          </Link>
        </div>
      ) : null}
    </article>
  );
}
