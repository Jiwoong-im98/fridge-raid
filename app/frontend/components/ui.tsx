"use client";

import Link from "next/link";
import type { ReactNode } from "react";

/** 화면 상단: ‹ 제목 + 오른쪽 보조 문구 (와이어프레임 공통) */
export function ScreenHeader({
  title,
  backHref,
  onBack,
  aside,
}: {
  title: string;
  backHref?: string;
  onBack?: () => void;
  aside?: ReactNode;
}) {
  const back = "‹";
  return (
    <header className="sticky top-0 z-10 flex items-center justify-between border-b border-zinc-200 bg-white/95 px-4 py-3 backdrop-blur">
      <div className="flex items-center gap-1">
        {onBack ? (
          <button type="button" onClick={onBack} aria-label="뒤로" className="-ml-1 rounded px-2 py-1 text-xl leading-none">
            {back}
          </button>
        ) : backHref ? (
          <Link href={backHref} aria-label="뒤로" className="-ml-1 rounded px-2 py-1 text-xl leading-none">
            {back}
          </Link>
        ) : null}
        <h1 className="text-lg font-bold">{title}</h1>
      </div>
      {aside ? <div className="text-sm text-zinc-500">{aside}</div> : null}
    </header>
  );
}

/** 하단 고정 주요 버튼 영역 (SCREENS 공통 원칙). 본문 아래에 같은 높이의 여백을 둔다 */
export function BottomBar({ children }: { children: ReactNode }) {
  return (
    <>
      <div aria-hidden className="h-24" />
      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-zinc-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-3xl gap-2 px-4 py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">{children}</div>
      </div>
    </>
  );
}

const base =
  "inline-flex min-h-12 flex-1 items-center justify-center rounded-xl px-4 text-base font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-600";

export function PrimaryButton(props: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const { className = "", ...rest } = props;
  return (
    <button
      type="button"
      {...rest}
      className={`${base} bg-orange-500 text-white hover:bg-orange-600 disabled:cursor-not-allowed disabled:bg-zinc-200 disabled:text-zinc-500 ${className}`}
    />
  );
}

export function SecondaryButton(props: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const { className = "", ...rest } = props;
  return (
    <button
      type="button"
      {...rest}
      className={`${base} border border-zinc-300 bg-white text-zinc-800 hover:bg-zinc-50 ${className}`}
    />
  );
}

/** 출처 배지: 색과 글자를 함께 쓴다 */
export function SourceBadge({ source }: { source: string }) {
  return source === "ai" ? (
    <span className="shrink-0 rounded-md bg-violet-100 px-2 py-0.5 text-xs font-medium text-violet-800">AI 생성</span>
  ) : (
    <span className="shrink-0 rounded-md bg-sky-100 px-2 py-0.5 text-xs font-medium text-sky-800">DB</span>
  );
}

export function AiNotice({ children }: { children?: ReactNode }) {
  return (
    <p className="rounded-xl border border-violet-200 bg-violet-50 px-4 py-3 text-sm text-violet-900">
      {children ?? "AI가 만든 레시피예요. 검수되지 않았으니 참고용으로 봐 주세요."}
    </p>
  );
}

export function Spinner({ label }: { label: string }) {
  return (
    <div role="status" className="flex flex-col items-center gap-3 py-10 text-zinc-600">
      <span aria-hidden className="h-10 w-10 animate-spin rounded-full border-4 border-zinc-200 border-t-orange-500" />
      <span>{label}</span>
    </div>
  );
}

/** 레시피 사진 (D-09). 식품안전나라 주소를 브라우저가 직접 불러온다. 못 불러오면 자리를 숨긴다 */
export function RecipePhoto({ src, alt = "", className = "" }: { src?: string | null; alt?: string; className?: string }) {
  if (!src) return null;
  return (
    // eslint-disable-next-line @next/next/no-img-element -- 외부 원본 주소를 그대로 쓴다 (next/image 최적화 서버를 거치지 않음)
    <img
      src={src}
      alt={alt}
      loading="lazy"
      referrerPolicy="no-referrer"
      className={`bg-zinc-100 object-cover ${className}`}
      onError={(e) => {
        e.currentTarget.style.display = "none";
      }}
    />
  );
}
