"use client";

import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";

import { AiNotice, BottomBar, PrimaryButton, ScreenHeader, SecondaryButton, SourceBadge, Spinner } from "@/components/ui";
import { ApiError, CANCELLED, getRecipe, type RecipeDetail } from "@/lib/api";
import { loadSession } from "@/lib/session";

type Mark = { label: string; className: string; have: boolean };

/** 보유 표시: 색과 글자를 함께 쓴다 (SCR-05 표시 규칙) */
function markOf(i: RecipeDetail["ingredients"][number], seasoningOn: boolean): Mark | null {
  if (i.is_basic_seasoning && seasoningOn) return { label: "✓ 기본 양념", className: "bg-green-100 text-green-800", have: true };
  if (i.owned === null) return null;
  return i.owned
    ? { label: "✓ 있음", className: "bg-green-100 text-green-800", have: true }
    : { label: "✕ 부족", className: "bg-red-100 text-red-800", have: false };
}

/** SCR-05 레시피 상세 */
export default function RecipeScreen({ params }: { params: Promise<{ id: string; recipeId: string }> }) {
  const { id, recipeId } = use(params);
  const router = useRouter();
  const [recipe, setRecipe] = useState<RecipeDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [tick, setTick] = useState(0);
  const [ctx, setCtx] = useState<{ seasoningOn: boolean; matchRate?: number }>({ seasoningOn: true });

  useEffect(() => {
    const ctrl = new AbortController();
    getRecipe(recipeId, id, ctrl.signal)
      .then((r) => {
        // 일치율·양념 토글은 이 분석의 화면 상태에서 가져온다
        const s = loadSession(id);
        setCtx({
          seasoningOn: s?.seasoningOn ?? true,
          matchRate: s?.result?.recommendations.find((x) => String(x.recipe_id) === recipeId)?.match_rate,
        });
        setRecipe(r);
      })
      .catch((e) => {
        if (e instanceof ApiError && e.code === CANCELLED) return;
        setError(e instanceof ApiError ? e : new ApiError("UNKNOWN", "레시피를 불러오지 못했어요"));
      });
    return () => ctrl.abort();
  }, [id, recipeId, tick]);

  const back = () => router.push(`/analyses/${id}/results`);
  const header = <ScreenHeader title="추천 결과" onBack={back} />;

  if (error) {
    return (
      <main className="flex flex-1 flex-col">
        {header}
        <div role="alert" className="m-4 space-y-4 rounded-xl border border-red-200 bg-red-50 p-5 text-red-800">
          <p className="font-semibold">✕ {error.message}</p>
          <div className="flex gap-2">
            {error.code !== "NOT_FOUND" ? <PrimaryButton
                onClick={() => {
                  setError(null);
                  setTick((t) => t + 1);
                }}
              >다시 시도</PrimaryButton> : null}
            <SecondaryButton onClick={back}>추천 결과로</SecondaryButton>
          </div>
        </div>
      </main>
    );
  }
  if (!recipe) {
    return (
      <main className="flex flex-1 flex-col">
        {header}
        <Spinner label="레시피를 불러오는 중이에요" />
      </main>
    );
  }

  const marks = recipe.ingredients.map((i) => markOf(i, ctx.seasoningOn));
  const haveCount = marks.filter((m) => m?.have).length;
  const lackCount = marks.filter((m) => m && !m.have).length;

  return (
    <main className="flex flex-1 flex-col">
      {header}
      <article className="flex flex-col gap-6 px-4 py-5">
        <section>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold">{recipe.title}</h1>
            <SourceBadge source={recipe.source} />
          </div>
          <p className="mt-1 text-zinc-600">
            {recipe.cook_time_min}분 · {recipe.difficulty} · {recipe.servings}인분
            {ctx.matchRate !== undefined ? ` · 일치율 ${Math.round(ctx.matchRate * 100)}%` : ""}
          </p>
        </section>

        {recipe.source === "ai" ? (
          <AiNotice>AI가 만든 레시피예요. 검수되지 않았으니 분량·조리 시간을 확인하며 만들어 주세요.</AiNotice>
        ) : null}

        <section>
          <h2 className="text-lg font-bold">
            재료{" "}
            <span className="text-sm font-normal text-zinc-500">
              보유 {haveCount} · 부족 {lackCount}
            </span>
          </h2>
          <ul className="mt-2 divide-y divide-zinc-100">
            {recipe.ingredients.map((i, n) => {
              const m = marks[n];
              return (
                <li key={`${i.name}-${n}`} className="flex items-center justify-between gap-3 py-2.5">
                  <span>
                    {i.name} <span className="text-sm text-zinc-500">{i.amount}</span>
                    {i.is_optional ? <span className="text-sm text-zinc-500"> (선택)</span> : null}
                  </span>
                  {m ? <span className={`shrink-0 rounded px-2 py-0.5 text-sm ${m.className}`}>{m.label}</span> : null}
                </li>
              );
            })}
          </ul>
        </section>

        <section>
          <h2 className="text-lg font-bold">만드는 법</h2>
          <ol className="mt-2 space-y-3">
            {recipe.steps.map((s, n) => (
              <li key={n} className="flex gap-3">
                <span
                  aria-hidden
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-zinc-900 text-sm font-bold text-white"
                >
                  {n + 1}
                </span>
                <span className="pt-0.5">
                  <span className="sr-only">{n + 1}단계: </span>
                  {s}
                </span>
              </li>
            ))}
          </ol>
        </section>

        <p className="rounded-xl border border-zinc-200 bg-zinc-50 px-4 py-3 text-sm text-zinc-600">
          알레르기·식품 안전은 판단하지 않아요. 재료의 알레르기 성분과 신선도는 직접 확인해 주세요.
        </p>
      </article>

      <BottomBar>
        <SecondaryButton onClick={back}>‹ 다른 레시피 보기</SecondaryButton>
      </BottomBar>
    </main>
  );
}
