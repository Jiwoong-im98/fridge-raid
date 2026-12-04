"use client";

import { useEffect, useState } from "react";

import { getHealth, type Health } from "@/lib/api";

type Row = { label: string; ok: boolean };

/** 02-setup 확인용: 서버·DB·Ollama 연결 상태. 색과 텍스트를 함께 쓴다 (PRD 7.2 접근성). */
export default function HealthStatus() {
  const [health, setHealth] = useState<Health | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    getHealth(ctrl.signal)
      .then(setHealth)
      .catch((e) => {
        if (e.name !== "AbortError") setFailed(true);
      });
    return () => ctrl.abort();
  }, []);

  if (failed) {
    return <p className="text-sm text-red-700">✕ 서버에 연결할 수 없어요 (http://localhost:8000)</p>;
  }
  if (!health) {
    return <p className="text-sm text-zinc-500">연결 상태 확인 중…</p>;
  }

  const rows: Row[] = [
    { label: "서버", ok: health.server === "ok" },
    { label: "DB", ok: health.db === "ok" },
    { label: "Ollama", ok: health.ollama === "ok" },
    { label: "비전 모델", ok: health.models.vision },
    { label: "텍스트 모델", ok: health.models.text },
  ];

  return (
    <ul className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-5">
      {rows.map((r) => (
        <li
          key={r.label}
          className={`rounded-md border px-2 py-1 ${r.ok ? "border-green-600 text-green-800" : "border-red-600 text-red-800"}`}
        >
          {r.ok ? "✓" : "✕"} {r.label} {r.ok ? "정상" : "연결 안 됨"}
        </li>
      ))}
    </ul>
  );
}
