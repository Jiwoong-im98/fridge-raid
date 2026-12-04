import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "냉장고 레시피",
  description: "재료 사진 한 장으로 지금 만들 수 있는 요리를 추천해요",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className="h-full antialiased">
      <body className="min-h-full flex flex-col bg-zinc-50 text-zinc-900">
        {/* 모바일 우선, 최대 너비 768px 중앙 정렬 (PRD 7.2) */}
        <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col bg-white">{children}</div>
      </body>
    </html>
  );
}
