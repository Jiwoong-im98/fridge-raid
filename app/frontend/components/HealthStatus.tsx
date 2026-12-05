"use client";

import { useEffect, useState } from "react";

import { ApiError, CANCELLED, getHealth, type Health } from "@/lib/api";

/** API-06 결과 중 문제가 있을 때만 안내를 보여 준다. 색과 텍스트를 함께 쓴다 (PRD 7.2 접근성). */
export default function HealthStatus() {
  const [health, setHealth] = useState<Health | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    getHealth(ctrl.signal)
      .then(setHealth)
      .catch((e) => {
        if (!(e instanceof ApiError && e.code === CANCELLED)) setFailed(true);
      });
    return () => ctrl.abort();
  }, []);

  const problems: string[] = [];
  if (failed) problems.push("서버에 연결할 수 없어요. 백엔드(docker compose)가 켜져 있는지 확인해 주세요.");
  else if (health) {
    if (health.db !== "ok") problems.push("DB에 연결할 수 없어요.");
    if (health.ollama !== "ok") problems.push("AI 서버(Ollama)에 연결할 수 없어요. Ollama를 실행해 주세요.");
    else {
      if (!health.models.vision) problems.push("재료 인식 모델이 설치되어 있지 않아요.");
      if (!health.models.text) problems.push("레시피 생성 모델이 설치되어 있지 않아요.");
    }
  }
  if (!problems.length) return null;

  return (
    <div role="alert" className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
      <p className="font-semibold">⚠ 지금은 분석이 안 될 수 있어요</p>
      <ul className="mt-1 list-disc pl-5">
        {problems.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ul>
    </div>
  );
}
