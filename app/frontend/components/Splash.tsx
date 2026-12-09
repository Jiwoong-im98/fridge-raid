"use client";

import { useEffect, useState } from "react";

import { SPLASH_KEY } from "@/lib/splash";

import Logo from "./Logo";
const SHOW_MS = 1200;
const FADE_MS = 400;

/**
 * 시작 화면 (SCR-09, 08). 앱을 처음 열 때 로고를 잠깐 보여 준다. 탭(세션)마다 한 번, 첫 화면(/)으로 들어올 때만.
 * 뒤의 첫 화면은 그동안 그대로 불러온다. 이미 본 탭이면 layout 의 인라인 스크립트가
 * 그리기 전에 <html class="no-splash"> 를 붙여 깜빡임 없이 숨긴다. 누르면 바로 닫힌다.
 */
export default function Splash() {
  const [phase, setPhase] = useState<"show" | "fade" | "gone">("show");

  useEffect(() => {
    if (document.documentElement.classList.contains("no-splash")) {
      const t = setTimeout(() => setPhase("gone"), 0); // 이미 본 탭: CSS 로 숨겨져 있으니 치우기만
      return () => clearTimeout(t);
    }
    try {
      sessionStorage.setItem(SPLASH_KEY, "1");
    } catch {
      /* 저장소를 못 쓰면 다음에도 보인다 */
    }
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const t1 = setTimeout(() => setPhase("fade"), reduce ? 600 : SHOW_MS);
    const t2 = setTimeout(() => setPhase("gone"), (reduce ? 600 : SHOW_MS) + FADE_MS);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, []);

  if (phase === "gone") return null;
  return (
    <div
      id="splash"
      aria-hidden
      onClick={() => setPhase("gone")}
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-white transition-opacity duration-[400ms] ${
        phase === "fade" ? "pointer-events-none opacity-0" : "opacity-100"
      }`}
    >
      <Logo size={112} className="splash-pop" />
      <p className="splash-rise text-2xl font-bold text-zinc-900">냉장고 레시피</p>
      <p className="splash-rise text-sm text-zinc-500">사진 한 장으로 오늘의 요리</p>
    </div>
  );
}
