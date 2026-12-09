import type { Metadata } from "next";

import Splash from "@/components/Splash";
import { SPLASH_KEY } from "@/lib/splash";

import "./globals.css";

export const metadata: Metadata = {
  title: "냉장고 레시피",
  description: "재료 사진 한 장으로 지금 만들 수 있는 요리를 추천해요",
};

// 이 탭에서 시작 화면을 이미 봤으면 그리기 전에 숨긴다 (새로고침·뒤로 가기에서 깜빡이지 않게)
// 첫 화면(/)으로 들어올 때만 보인다. 결과·상세·둘러보기 주소로 바로 열거나 새로고침하면 화면을 가리지 않는다 (08)
const splashScript = `try{if(location.pathname!=="/"||sessionStorage.getItem(${JSON.stringify(SPLASH_KEY)}))document.documentElement.classList.add("no-splash")}catch(e){}`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className="h-full antialiased" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: splashScript }} />
      </head>
      <body className="min-h-full flex flex-col bg-zinc-50 text-zinc-900">
        <Splash />
        {/* 모바일 우선, 최대 너비 768px 중앙 정렬 (PRD 7.2) */}
        <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col bg-white">{children}</div>
      </body>
    </html>
  );
}
