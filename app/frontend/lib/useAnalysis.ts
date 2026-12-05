"use client";

import { useCallback, useEffect, useState } from "react";

import type { Phase } from "@/components/ProgressOverlay";

import { ApiError, CANCELLED, getAnalysis, type AnalysisDetail } from "./api";
import { chipKey, loadSession, saveSession, type AnalysisSession } from "./session";

export type Failure = { phase: Phase; code: string; message: string };

export type Loaded =
  | { kind: "loading" }
  | { kind: "ready"; session: AnalysisSession; failure?: Failure }
  | { kind: "pending"; phase: Phase; startedAt: number } // 새로고침 전에 보낸 요청을 서버가 아직 처리 중
  | { kind: "failed"; failure: Failure } // 재료 인식 단계에서 실패해서 보여 줄 재료가 없음
  | { kind: "error"; code: string; message: string }; // 분석 기록 없음·서버 연결 실패

const POLL_MS = 3000;

/** API-04 응답을 화면 상태로 바꾼다. 화면에서 고친 재료(prev)가 있으면 그것을 우선한다 */
function fromDetail(d: AnalysisDetail, prev: AnalysisSession | null): Partial<AnalysisSession> {
  const chips =
    prev?.chips && prev.chips.length
      ? prev.chips
      : d.confirmed
        ? d.confirmed.ingredients.map((name) => ({ key: chipKey(), name, quantity: "", needsCheck: false }))
        : (d.detected?.ingredients ?? []).map((i) => ({
            key: chipKey(),
            name: i.name,
            quantity: i.quantity,
            needsCheck: i.low_confidence,
          }));
  const recs = d.recommendations;
  return {
    chips,
    unregistered: prev?.unregistered ?? d.detected?.unregistered ?? [],
    seasoningOn: d.confirmed?.basic_seasoning_on ?? prev?.seasoningOn ?? true,
    detectedCount: prev?.detectedCount ?? d.detected?.ingredients.length ?? chips.length,
    pending: undefined,
    result:
      d.status === "completed"
        ? {
            analysis_id: d.id,
            status: d.status,
            recommendations: recs,
            generated_count: recs.filter((r) => r.source === "ai").length,
            shortfall: Math.max(0, 3 - recs.length),
            empty_reason: recs.length ? null : "no_match",
            elapsed_ms: d.timings?.total_ms ?? 0,
          }
        : undefined,
  };
}

function failureOf(d: AnalysisDetail): Failure {
  return {
    phase: d.error?.step === "recommend" ? "recommend" : "recognize",
    code: d.error?.code ?? "UNKNOWN",
    message: d.error?.message || "처리하지 못했어요. 다시 시도해 주세요",
  };
}

/**
 * 분석 화면 상태를 불러온다 (SCREENS 7 · 05 할 일 7).
 * sessionStorage 에 있으면 그대로 쓰고, 없거나 추천 요청 중에 새로고침했으면 API-04 로 복구한다.
 * need="result" 이면 추천 결과가 있어야 sessionStorage 를 쓴다.
 */
export function useAnalysis(id: string, need: "chips" | "result") {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading" });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const local = loadSession(id);
    const useLocal = local && !local.pending && (need === "chips" || local.result);
    const ctrl = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const startedAt = Date.now();

    const poll = async () => {
      if (useLocal) {
        setLoaded({ kind: "ready", session: local });
        return;
      }
      try {
        const d = await getAnalysis(id, ctrl.signal);
        if (d.status === "uploaded" || d.status === "recognizing" || d.status === "recommending") {
          setLoaded({ kind: "pending", phase: d.status === "recommending" ? "recommend" : "recognize", startedAt });
          timer = setTimeout(poll, POLL_MS);
          return;
        }
        if (d.status === "failed" && !d.detected) {
          setLoaded({ kind: "failed", failure: failureOf(d) });
          return;
        }
        const session = saveSession(id, fromDetail(d, local));
        setLoaded({ kind: "ready", session, failure: d.status === "failed" ? failureOf(d) : undefined });
      } catch (e) {
        if (e instanceof ApiError && e.code === CANCELLED) return;
        const err = e instanceof ApiError ? e : new ApiError("UNKNOWN", "불러오지 못했어요");
        setLoaded({ kind: "error", code: err.code, message: err.message });
      }
    };
    void poll();
    return () => {
      ctrl.abort();
      clearTimeout(timer);
    };
  }, [id, need, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { loaded, reload };
}
