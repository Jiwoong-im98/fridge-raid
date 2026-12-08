"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { RecipePhoto, ScreenHeader, SecondaryButton, Spinner } from "@/components/ui";
import { ApiError, CANCELLED, listRecipes, type RecipeCardItem, type RecipeList } from "@/lib/api";

const PAGE = 40;

/** SCR-08 레시피 둘러보기: 분류 탭 · 검색 · 사진 카드. 분류·검색어는 주소(?c=&q=)에 두어 상세에서 돌아와도 유지한다 */
export default function RecipesScreen() {
  const router = useRouter();
  const params = useSearchParams();
  const category = params.get("c") ?? "";
  const query = params.get("q") ?? "";
  const [input, setInput] = useState(query);
  const [tick, setTick] = useState(0);

  const setParams = (c: string, q: string) => {
    const s = new URLSearchParams();
    if (c) s.set("c", c);
    if (q) s.set("q", q);
    router.replace(s.size ? `/recipes?${s}` : "/recipes", { scroll: false });
  };

  // 검색어는 입력이 멈추고 0.3초 뒤에 반영한다
  useEffect(() => {
    if (input.trim() === query) return;
    const t = setTimeout(() => setParams(category, input.trim()), 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [input]);

  // 요청(분류·검색어·다시 시도)마다 키를 두고, 그 키의 결과만 화면에 쓴다
  const reqKey = `${category}|${query}|${tick}`;
  const [res, setRes] = useState<{ key: string; data?: RecipeList; error?: string } | null>(null);
  const [extra, setExtra] = useState<{ key: string; items: RecipeCardItem[] }>({ key: "", items: [] });
  const [loadingMore, setLoadingMore] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    listRecipes({ category, q: query, limit: PAGE, offset: 0 }, ctrl.signal)
      .then((d) => setRes({ key: reqKey, data: d }))
      .catch((e) => {
        if (e instanceof ApiError && e.code === CANCELLED) return;
        setRes({ key: reqKey, error: e instanceof ApiError ? e.message : "레시피를 불러오지 못했어요" });
      });
    return () => ctrl.abort();
  }, [category, query, reqKey]);

  const current = res?.key === reqKey ? res : null;
  const data = current?.data ?? null;
  const error = current?.error ?? null;
  const items = data ? [...data.items, ...(extra.key === reqKey ? extra.items : [])] : [];

  const more = () => {
    setLoadingMore(true);
    listRecipes({ category, q: query, limit: PAGE, offset: items.length })
      .then((d) => setExtra((prev) => ({ key: reqKey, items: [...(prev.key === reqKey ? prev.items : []), ...d.items] })))
      .catch(() => setRes({ key: reqKey, error: "더 불러오지 못했어요" }))
      .finally(() => setLoadingMore(false));
  };

  const total = data?.categories.reduce((a, c) => a + c.count, 0) ?? 0;
  const tabs = [{ name: "", label: "전체", count: total }, ...(data?.categories ?? []).map((c) => ({ name: c.name, label: c.name, count: c.count }))];

  return (
    <main className="flex flex-1 flex-col">
      <ScreenHeader
        title="레시피 둘러보기"
        onBack={() => (window.history.length > 1 ? router.back() : router.push("/"))}
        aside={data ? `${data.total.toLocaleString()}개` : undefined}
      />
      <div className="sticky top-[53px] z-10 flex flex-col gap-2 border-b border-zinc-200 bg-white/95 px-4 py-3 backdrop-blur">
        <input
          type="search"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="요리 이름이나 재료로 찾기 (예: 두부)"
          aria-label="레시피 검색"
          maxLength={30}
          className="w-full rounded-lg border border-zinc-300 px-3 py-2"
        />
        <nav aria-label="분류" className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
          {tabs.map((t) => (
            <button
              key={t.label}
              type="button"
              aria-pressed={category === t.name}
              onClick={() => setParams(t.name, query)}
              className={`shrink-0 rounded-full border px-3 py-1 text-sm ${
                category === t.name ? "border-orange-500 bg-orange-500 text-white" : "border-zinc-300 bg-white text-zinc-700"
              }`}
            >
              {t.label} <span className="opacity-70">{t.count}</span>
            </button>
          ))}
        </nav>
      </div>

      {error ? (
        <div role="alert" className="m-4 flex items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-red-800">
          <span>{error}</span>
          <button type="button" className="rounded border border-red-300 px-3 py-1" onClick={() => setTick((t) => t + 1)}>
            다시 시도
          </button>
        </div>
      ) : !data ? (
        <Spinner label="레시피를 불러오는 중이에요" />
      ) : items.length === 0 ? (
        <p className="px-4 py-10 text-center text-zinc-600">찾는 레시피가 없어요. 다른 이름이나 재료로 찾아 보세요.</p>
      ) : (
        <div className="px-4 py-4">
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {items.map((r) => (
              <li key={r.id}>
                <Link
                  href={`/recipes/${r.id}`}
                  className="flex h-full flex-col overflow-hidden rounded-xl border border-zinc-200 bg-white transition hover:border-orange-300 hover:shadow-sm focus-visible:outline-2 focus-visible:outline-orange-600"
                >
                  {r.image_url ? (
                    <RecipePhoto src={r.image_url} alt="" className="aspect-[4/3] w-full" />
                  ) : (
                    <div aria-hidden className="flex aspect-[4/3] w-full items-center justify-center bg-orange-50 text-3xl">
                      🍳
                    </div>
                  )}
                  <div className="flex flex-1 flex-col gap-1 p-2.5">
                    <h2 className="text-sm font-bold leading-snug">{r.title}</h2>
                    <p className="mt-auto text-xs text-zinc-500">
                      {r.category} · {r.cook_time_min}분 · {r.difficulty}
                    </p>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
          {items.length < data.total ? (
            <div className="mt-4 flex">
              <SecondaryButton onClick={more} disabled={loadingMore}>
                {loadingMore ? "불러오는 중…" : `더 보기 (${items.length}/${data.total})`}
              </SecondaryButton>
            </div>
          ) : null}
          <p className="mt-6 text-xs text-zinc-500">
            레시피·사진 출처: 식품의약품안전처 식품안전나라 「조리식품의 레시피 DB」 (직접 작성한 레시피 50개 제외). 사진은 인터넷 연결이
            필요해요.
          </p>
        </div>
      )}
    </main>
  );
}
