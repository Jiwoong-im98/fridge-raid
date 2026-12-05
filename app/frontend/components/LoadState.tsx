"use client";

import { useRouter } from "next/navigation";

import type { Loaded } from "@/lib/useAnalysis";

import ProgressOverlay from "./ProgressOverlay";
import { PrimaryButton, SecondaryButton, Spinner } from "./ui";

/** useAnalysis 의 ready 가 아닌 상태를 공통으로 보여 준다. ready 이면 null */
export default function LoadState({ loaded, onReload }: { loaded: Loaded; onReload: () => void }) {
  const router = useRouter();
  const home = () => router.push("/");

  switch (loaded.kind) {
    case "loading":
      return <Spinner label="불러오는 중이에요" />;
    case "pending":
      return (
        <ProgressOverlay
          state={{ kind: "running", phase: loaded.phase, startedAt: loaded.startedAt, resumed: true }}
          keepNote=""
          onRetry={onReload}
          onHome={home}
        />
      );
    case "failed":
      // 새로고침 뒤에는 사진이 화면에 남아 있지 않으므로 '다시 시도'는 처음 화면으로 보낸다
      return (
        <ProgressOverlay
          state={{ kind: "error", ...loaded.failure }}
          keepNote="사진을 다시 골라 주세요."
          onRetry={home}
          onHome={home}
        />
      );
    case "error":
      return (
        <div role="alert" className="m-4 space-y-4 rounded-xl border border-red-200 bg-red-50 p-5 text-red-800">
          <p className="font-semibold">✕ {loaded.message}</p>
          <div className="flex gap-2">
            {loaded.code !== "NOT_FOUND" ? <PrimaryButton onClick={onReload}>다시 시도</PrimaryButton> : null}
            <SecondaryButton onClick={home}>처음으로</SecondaryButton>
          </div>
        </div>
      );
    default:
      return null;
  }
}
