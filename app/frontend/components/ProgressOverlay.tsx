"use client";

import { useEffect, useRef, useState } from "react";

import { PrimaryButton, SecondaryButton } from "./ui";

/** SCR-02 진행 상태 오버레이. 화면이 요청 단계를 직접 표시한다 (D-07 MVP 방식) */
export type Phase = "recognize" | "recommend";

export type OverlayState =
  | { kind: "running"; phase: Phase; startedAt: number; resumed?: boolean }
  | { kind: "error"; phase: Phase; code: string; message: string };

const STEPS = ["사진 업로드", "재료 인식", "재료 확인", "레시피 추천"] as const;

type StepState = "done" | "running" | "failed" | "waiting";

function stepStates(state: OverlayState): StepState[] {
  const failedOrRunning: StepState = state.kind === "error" ? "failed" : "running";
  if (state.phase === "recognize") return ["done", failedOrRunning, "waiting", "waiting"];
  return ["done", "done", "done", failedOrRunning];
}

const LABEL: Record<StepState, string> = { done: "완료", running: "진행 중", failed: "실패", waiting: "대기" };

function StepIcon({ state, n }: { state: StepState; n: number }) {
  const cls = "flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-sm font-bold";
  if (state === "done") return <span aria-hidden className={`${cls} bg-zinc-900 text-white`}>✓</span>;
  if (state === "failed") return <span aria-hidden className={`${cls} bg-red-600 text-white`}>!</span>;
  if (state === "running") return <span aria-hidden className={`${cls} border-2 border-orange-500 text-orange-600`}>{n}</span>;
  return <span aria-hidden className={`${cls} border-2 border-zinc-300 text-zinc-400`}>{n}</span>;
}

const RUNNING_TEXT: Record<Phase, { title: string; hint: string }> = {
  // 예상 시간은 03·04 측정값 기준 (인식 2~14초, 추천 25~50초)
  recognize: { title: "재료를 찾고 있어요", hint: "보통 15초 안에 끝나요" },
  recommend: { title: "레시피를 고르고 있어요", hint: "저장된 레시피를 찾고, 없으면 AI가 만들어요 · AI가 만들 때는 30초 안팎, 처음에는 1분 가까이 걸릴 수 있어요" },
};

/** 오류 코드별 해결 방법 (SCREENS SCR-02 예외 표) */
function helpFor(code: string): string | null {
  switch (code) {
    case "ERR-04":
      return "Ollama가 실행 중인지 확인한 뒤 다시 시도해 주세요.";
    case "ERR-07":
      return "다른 GPU 프로그램(게임·영상 편집 등)을 닫고 다시 시도해 주세요.";
    case "NETWORK":
      return "백엔드 서버(docker compose)가 켜져 있는지 확인해 주세요.";
    default:
      return null;
  }
}

export default function ProgressOverlay({
  state,
  keepNote,
  onCancel,
  onRetry,
  onHome,
}: {
  state: OverlayState;
  keepNote: string; // 예: "올린 사진은 그대로 있어요"
  onCancel?: () => void;
  onRetry: () => void;
  onHome: () => void;
}) {
  const [now, setNow] = useState(() => Date.now());
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (state.kind !== "running") return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [state]);

  useEffect(() => {
    dialogRef.current?.focus();
  }, [state.kind]);

  const steps = stepStates(state);
  const elapsed = state.kind === "running" ? Math.max(0, Math.floor((now - state.startedAt) / 1000)) : 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-zinc-900/60 p-4">
      <div
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-label={state.kind === "error" ? "오류" : RUNNING_TEXT[state.phase].title}
        className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-xl outline-none"
      >
        <ol className="space-y-3">
          {STEPS.map((label, i) => (
            <li key={label} className="flex items-center gap-3">
              <StepIcon state={steps[i]} n={i + 1} />
              <span className={`flex-1 ${steps[i] === "waiting" ? "text-zinc-400" : ""}`}>{label}</span>
              <span className={`text-sm ${steps[i] === "failed" ? "font-semibold text-red-700" : "text-zinc-500"}`}>
                {LABEL[steps[i]]}
              </span>
            </li>
          ))}
        </ol>

        {state.kind === "running" ? (
          <div className="mt-6 flex flex-col items-center gap-2 text-center" aria-live="polite">
            <span aria-hidden className="h-10 w-10 animate-spin rounded-full border-4 border-zinc-200 border-t-orange-500" />
            <p className="mt-2 text-lg font-semibold">{RUNNING_TEXT[state.phase].title}</p>
            <p className="text-sm text-zinc-600">
              {elapsed}초 지났어요 · {RUNNING_TEXT[state.phase].hint}
            </p>
            {state.resumed ? <p className="text-sm text-zinc-500">새로고침 전에 시작한 요청을 기다리고 있어요</p> : null}
            {onCancel ? (
              <SecondaryButton className="mt-4 w-full" onClick={onCancel}>
                취소
              </SecondaryButton>
            ) : null}
          </div>
        ) : (
          <div className="mt-6 space-y-4">
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
              <p className="font-semibold">{state.message}</p>
              {helpFor(state.code) ? <p className="mt-1">{helpFor(state.code)}</p> : null}
              <p className="mt-1">{keepNote}</p>
            </div>
            <PrimaryButton className="w-full" onClick={onRetry}>
              다시 시도
            </PrimaryButton>
            <SecondaryButton className="w-full" onClick={onHome}>
              처음으로
            </SecondaryButton>
          </div>
        )}
      </div>
    </div>
  );
}
