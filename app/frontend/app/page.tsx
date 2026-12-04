import HealthStatus from "@/components/HealthStatus";

/** SCR-01 사진 업로드 (첫 화면). 02-setup 단계의 빈 화면 — 업로드 기능은 05-frontend 에서 만든다. */
export default function UploadPage() {
  return (
    <main className="flex flex-1 flex-col gap-8 px-5 py-10">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold">냉장고 레시피</h1>
        <p className="text-zinc-600">재료 사진 한 장으로 지금 만들 수 있는 요리를 추천해요.</p>
      </header>

      <section
        aria-label="사진 업로드 영역"
        className="flex flex-1 items-center justify-center rounded-xl border-2 border-dashed border-zinc-300 p-10 text-center text-zinc-500"
      >
        사진 업로드 (준비 중)
      </section>

      <section aria-label="연결 상태" className="space-y-2">
        <h2 className="text-sm font-semibold text-zinc-700">연결 상태</h2>
        <HealthStatus />
      </section>
    </main>
  );
}
