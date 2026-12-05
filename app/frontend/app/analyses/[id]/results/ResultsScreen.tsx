"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect } from "react";

import LoadState from "@/components/LoadState";
import { AiNotice, BottomBar, PrimaryButton, ScreenHeader, SecondaryButton, SourceBadge } from "@/components/ui";
import type { Recommendation } from "@/lib/api";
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
  const result = session?.result;
  const recs = result?.recommendations ?? [];

  return (
    <main className="flex flex-1 flex-col">
      <ScreenHeader
        title="추천 레시피"
        onBack={back}
        aside={session ? `재료 ${session.chips.length}개 기준` : undefined}
      />

      {loaded.kind !== "ready" ? (
        <LoadState loaded={loaded} onReload={reload} />
      ) : !result ? null : recs.length === 0 ? (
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
            <p className="text-sm text-zinc-500">일치율 → 부족 재료 수 → 조리 시간 순</p>
            <ol className="flex flex-col gap-3">
              {recs.map((r) => (
                <li key={r.recipe_id}>
                  <RecipeCard id={id} r={r} />
                </li>
              ))}
            </ol>
            {result.shortfall > 0 ? (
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
          </BottomBar>
        </>
      )}
    </main>
  );
}

function RecipeCard({ id, r }: { id: string; r: Recommendation }) {
  const pct = Math.round(r.match_rate * 100);
  return (
    <Link
      href={`/analyses/${id}/recipes/${r.recipe_id}`}
      className="block rounded-xl border border-zinc-200 p-4 transition hover:border-orange-300 hover:shadow-sm focus-visible:outline-2 focus-visible:outline-orange-600"
    >
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-lg font-bold">{r.title}</h2>
        <SourceBadge source={r.source} />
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
    </Link>
  );
}
