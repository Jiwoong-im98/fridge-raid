"use client";

import { useRouter } from "next/navigation";
import { use, useEffect, useRef, useState } from "react";

import IngredientInput from "@/components/IngredientInput";
import IngredientSheet from "@/components/IngredientSheet";
import LoadState from "@/components/LoadState";
import ProgressOverlay, { type OverlayState } from "@/components/ProgressOverlay";
import { BottomBar, PrimaryButton, ScreenHeader } from "@/components/ui";
import { ApiError, CANCELLED, recommend } from "@/lib/api";
import { chipKey, saveSession, type AnalysisSession, type Chip } from "@/lib/session";
import { useAnalysis } from "@/lib/useAnalysis";

/** SCR-03 재료 확인·수정 (핵심 화면) */
export default function ConfirmScreen({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { loaded, reload } = useAnalysis(id, "chips");

  if (loaded.kind !== "ready") {
    return (
      <main className="flex flex-1 flex-col">
        <ScreenHeader title="재료 확인" backHref="/" aside="3 / 4 단계" />
        <LoadState loaded={loaded} onReload={reload} />
      </main>
    );
  }
  // 불러온 분석이 바뀌면 편집 상태를 새로 시작한다
  return <Editor key={`${id}:${loaded.session.chips.map((c) => c.key).join()}`} id={id} initial={loaded.session} failure={loaded.failure} />;
}

function Editor({
  id,
  initial,
  failure,
}: {
  id: string;
  initial: AnalysisSession;
  failure?: { phase: "recognize" | "recommend"; code: string; message: string };
}) {
  const router = useRouter();
  const ctrlRef = useRef<AbortController | null>(null);
  const [chips, setChips] = useState<Chip[]>(initial.chips);
  const [seasoningOn, setSeasoningOn] = useState(initial.seasoningOn);
  const [draft, setDraft] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [overlay, setOverlay] = useState<OverlayState | null>(
    failure?.phase === "recommend" ? { kind: "error", ...failure } : null,
  );

  useEffect(() => () => ctrlRef.current?.abort(), []);

  /** 이전 목록을 받아 갱신한다 (연달아 눌러도 앞의 변경이 사라지지 않게) */
  function update(fn: (prev: Chip[]) => Chip[]) {
    setChips((prev) => {
      const next = fn(prev);
      saveSession(id, { chips: next });
      return next;
    });
  }

  function add(name: string) {
    const n = name.trim();
    if (!n) return;
    if (chips.some((c) => c.name === n)) {
      setNotice(`'${n}'은(는) 이미 있어요.`);
    } else {
      update((prev) => [...prev, { key: chipKey(), name: n, quantity: "", needsCheck: false }]);
      setNotice(null);
    }
    setDraft("");
  }

  async function runRecommend() {
    if (!chips.length) return;
    ctrlRef.current?.abort();
    const ctrl = new AbortController();
    ctrlRef.current = ctrl;
    saveSession(id, { chips, seasoningOn, pending: "recommend", result: undefined });
    setOverlay({ kind: "running", phase: "recommend", startedAt: Date.now() });
    try {
      const body = { analysis_id: id, ingredients: chips.map((c) => c.name), basic_seasoning_on: seasoningOn };
      // 08: 저장된 레시피를 먼저 받아 결과 화면으로 간다. 부족분은 결과 화면에서 이어서 만든다.
      // 저장된 레시피가 하나도 없으면 보여 줄 것이 없으므로 여기서 바로 생성까지 기다린다
      let res = await recommend({ ...body, generate: false }, ctrl.signal);
      if (res.generation_pending && res.recommendations.length === 0) {
        res = await recommend(body, ctrl.signal);
      }
      saveSession(id, { result: res, pending: undefined });
      setOverlay(null);
      router.push(`/analyses/${id}/results`);
    } catch (e) {
      saveSession(id, { pending: undefined });
      const err = e instanceof ApiError ? e : new ApiError("UNKNOWN", "알 수 없는 오류가 발생했어요");
      if (err.code === CANCELLED) {
        setOverlay(null); // 취소: 고친 재료 목록은 그대로 (SCREENS SCR-02 #3)
        return;
      }
      if (err.code === "ERR-03") {
        setOverlay(null);
        setNotice(err.message);
        return;
      }
      setOverlay({ kind: "error", phase: "recommend", code: err.code, message: err.message });
    }
  }

  const editingChip = chips.find((c) => c.key === editing);
  const needsCheckCount = chips.filter((c) => c.needsCheck).length;
  const detected = initial.detectedCount ?? initial.chips.length;

  return (
    <main className="flex flex-1 flex-col">
      <ScreenHeader title="재료 확인" backHref="/" aside="3 / 4 단계" />

      <div className="flex flex-1 flex-col gap-5 px-4 py-5">
        {detected > 0 ? (
          <section className="flex items-center gap-4">
            {initial.thumbnail ? (
              // eslint-disable-next-line @next/next/no-img-element -- sessionStorage 의 작은 썸네일(data URL)
              <img src={initial.thumbnail} alt="올린 사진" className="h-20 w-20 shrink-0 rounded-xl object-cover" />
            ) : null}
            <div>
              <h2 className="text-lg font-bold">재료 {detected}개를 찾았어요</h2>
              <p className="text-sm text-zinc-600">틀린 재료는 고치고, 빠진 재료는 추가해 주세요.</p>
            </div>
          </section>
        ) : (
          <section className="rounded-xl border border-zinc-200 bg-zinc-50 p-5 text-center">
            <h2 className="text-lg font-bold">재료를 찾지 못했어요</h2>
            <p className="mt-1 text-sm text-zinc-600">
              사진이 어둡거나 재료가 가려졌을 수 있어요.
              <br />
              아래에서 재료를 직접 입력해 주세요.
            </p>
          </section>
        )}

        {chips.length ? (
          <section aria-label="재료 목록" className="space-y-2">
            <ul className="flex flex-wrap gap-2">
              {chips.map((c) => (
                <li
                  key={c.key}
                  className={`inline-flex items-center rounded-full border-2 ${
                    c.needsCheck ? "border-dashed border-amber-500 bg-amber-50" : "border-zinc-300 bg-white"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setEditing(c.key)}
                    aria-label={`${c.name}${c.quantity ? ` ${c.quantity}` : ""}${c.needsCheck ? ", 확인 필요" : ""} — 눌러서 수정`}
                    className="flex min-h-10 items-center gap-1.5 py-1.5 pr-1 pl-4"
                  >
                    <span>
                      {c.name}
                      {c.needsCheck ? "?" : ""}
                    </span>
                    {c.quantity ? <span className="text-sm text-zinc-500">{c.quantity}</span> : null}
                    {c.needsCheck ? (
                      <span className="rounded bg-amber-200 px-1.5 py-0.5 text-xs font-medium text-amber-900">확인 필요</span>
                    ) : null}
                  </button>
                  <button
                    type="button"
                    onClick={() => update((prev) => prev.filter((x) => x.key !== c.key))}
                    aria-label={`${c.name} 삭제`}
                    className="flex min-h-10 min-w-10 items-center justify-center rounded-full pr-2 text-lg text-zinc-500 hover:text-zinc-900"
                  >
                    ×
                  </button>
                </li>
              ))}
            </ul>
            {needsCheckCount ? (
              <p className="text-sm text-zinc-600">
                점선 칩은 인식이 확실하지 않은 재료예요 ({needsCheckCount}개). 눌러서 확인해 주세요.
              </p>
            ) : null}
          </section>
        ) : null}

        <section className="space-y-2">
          <IngredientInput
            label="재료 추가"
            placeholder="+ 재료 추가 (예: 감자)"
            value={draft}
            onChange={(v) => {
              setDraft(v);
              setNotice(null);
            }}
            onPick={add}
          />
          {notice ? (
            <p role="status" className="text-sm text-amber-800">
              ⚠ {notice}
            </p>
          ) : null}
          {initial.unregistered.length ? (
            <details className="text-sm text-zinc-600">
              <summary className="cursor-pointer">이름을 몰라서 뺀 재료가 {initial.unregistered.length}개 있어요</summary>
              <p className="mt-1">
                사진에서 이렇게 보였어요: {initial.unregistered.join(", ")}. 맞는 재료가 있으면 직접 추가해 주세요.
              </p>
            </details>
          ) : null}
          {detected === 0 ? (
            <button type="button" onClick={() => router.push("/")} className="text-sm text-zinc-600 underline">
              사진 다시 찍기 ›
            </button>
          ) : null}
        </section>

        <section className="flex items-center justify-between gap-4 rounded-xl border border-zinc-200 px-4 py-3">
          <div>
            <p className="font-semibold" id="seasoning-label">
              기본 양념은 있다고 보기
            </p>
            <p className="text-sm text-zinc-500">소금·간장·식용유·설탕 등</p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={seasoningOn}
            aria-labelledby="seasoning-label"
            onClick={() => {
              setSeasoningOn(!seasoningOn);
              saveSession(id, { seasoningOn: !seasoningOn });
            }}
            className="flex shrink-0 items-center gap-2"
          >
            <span className="w-6 text-sm text-zinc-600">{seasoningOn ? "켬" : "끔"}</span>
            <span
              aria-hidden
              className={`relative h-7 w-12 rounded-full transition ${seasoningOn ? "bg-orange-500" : "bg-zinc-300"}`}
            >
              <span
                className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition-all ${seasoningOn ? "left-6" : "left-1"}`}
              />
            </span>
          </button>
        </section>
      </div>

      <BottomBar>
        <PrimaryButton disabled={!chips.length} onClick={runRecommend}>
          {chips.length ? `레시피 추천 (재료 ${chips.length}개)` : "재료를 1개 이상 추가해 주세요"}
        </PrimaryButton>
      </BottomBar>

      {editingChip ? (
        <IngredientSheet
          chip={editingChip}
          onClose={() => setEditing(null)}
          onDelete={() => {
            update((prev) => prev.filter((c) => c.key !== editingChip.key));
            setEditing(null);
          }}
          onSave={(name, quantity) => {
            if (name !== editingChip.name && chips.some((c) => c.name === name)) {
              // 같은 이름으로 바꾸면 하나로 합친다
              update((prev) => prev.filter((c) => c.key !== editingChip.key));
            } else {
              update((prev) => prev.map((c) => (c.key === editingChip.key ? { ...c, name, quantity, needsCheck: false } : c)));
            }
            setEditing(null);
          }}
        />
      ) : null}

      {overlay ? (
        <ProgressOverlay
          state={overlay}
          keepNote="고친 재료 목록은 그대로 있어요."
          onCancel={() => ctrlRef.current?.abort()}
          onRetry={runRecommend}
          onHome={() => router.push("/")}
        />
      ) : null}
    </main>
  );
}
