"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import HealthStatus from "@/components/HealthStatus";
import Logo from "@/components/Logo";
import ProgressOverlay, { type OverlayState } from "@/components/ProgressOverlay";
import { BottomBar, PrimaryButton, SecondaryButton } from "@/components/ui";
import { analyze, ApiError, CANCELLED } from "@/lib/api";
import { chipKey, makeThumbnail, saveSession } from "@/lib/session";

const ALLOWED = ["image/jpeg", "image/png", "image/webp"];
const MAX_MB = 10;

function formatSize(bytes: number) {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)}MB` : `${Math.ceil(bytes / 1024)}KB`;
}

/** 화면에서 먼저 형식·용량을 검사한다 (FR-UPL-05). 서버도 다시 검사한다 */
function checkFile(file: File): string | null {
  if (!ALLOWED.includes(file.type)) return "올릴 수 없는 사진이에요. JPG·PNG·WEBP만 올릴 수 있어요.";
  if (file.size > MAX_MB * 1024 * 1024)
    return `올릴 수 없는 사진이에요. ${MAX_MB}MB 이하만 올릴 수 있어요. (선택한 사진: ${formatSize(file.size)})`;
  return null;
}

/** SCR-01 사진 업로드 */
export default function UploadScreen() {
  const router = useRouter();
  const albumRef = useRef<HTMLInputElement>(null);
  const cameraRef = useRef<HTMLInputElement>(null);
  const ctrlRef = useRef<AbortController | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; name: string } | null>(null);
  const [dragging, setDragging] = useState(false);
  const [overlay, setOverlay] = useState<OverlayState | null>(null);

  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview);
  }, [preview]);

  // 다른 화면으로 갔다가 돌아와도 진행 중 요청이 남지 않게 한다 (Activity 로 화면이 숨겨질 때)
  useEffect(() => () => ctrlRef.current?.abort(), []);

  function pick(f: File | undefined | null) {
    if (!f) return;
    const problem = checkFile(f);
    if (problem) {
      setError({ message: problem, name: f.name });
      setFile(null);
      setPreview(null);
      return;
    }
    setError(null);
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  async function start() {
    if (!file) return;
    ctrlRef.current?.abort();
    const ctrl = new AbortController();
    ctrlRef.current = ctrl;
    setOverlay({ kind: "running", phase: "recognize", startedAt: Date.now() });
    try {
      const [res, thumbnail] = await Promise.all([analyze(file, ctrl.signal), makeThumbnail(file)]);
      saveSession(res.analysis_id, {
        chips: res.ingredients.map((i) => ({
          key: chipKey(),
          name: i.name,
          quantity: i.quantity,
          needsCheck: i.low_confidence,
        })),
        unregistered: res.unregistered,
        seasoningOn: true,
        detectedCount: res.ingredients.length,
        thumbnail,
        result: undefined,
      });
      setOverlay(null);
      router.push(`/analyses/${res.analysis_id}`);
    } catch (e) {
      const err = e instanceof ApiError ? e : new ApiError("UNKNOWN", "알 수 없는 오류가 발생했어요");
      if (err.code === CANCELLED) {
        setOverlay(null); // 취소: 사진은 그대로 두고 SCR-01 로 (SCREENS SCR-02 #3)
        return;
      }
      if (err.code === "ERR-01" || err.code === "ERR-02") {
        setOverlay(null);
        setError({ message: err.message, name: file.name });
        return;
      }
      setOverlay({ kind: "error", phase: "recognize", code: err.code, message: err.message });
    }
  }

  return (
    <main className="flex flex-1 flex-col">
      <header className="flex items-center justify-between border-b border-zinc-200 px-4 py-3">
        <p className="flex items-center gap-2 text-lg font-bold">
          <Logo size={28} className="rounded-lg" />
          냉장고 레시피
        </p>
        <Link href="/recipes" className="rounded-lg border border-zinc-300 px-3 py-1.5 text-sm font-medium text-zinc-700 hover:border-orange-300">
          레시피 둘러보기
        </Link>
      </header>

      <div className="flex flex-1 flex-col gap-5 px-4 py-6">
        <section className="space-y-1">
          <h1 className="text-2xl font-bold">냉장고 사진 한 장이면 돼요</h1>
          <p className="text-zinc-600">사진 속 재료를 찾아서 지금 만들 수 있는 요리를 추천해 드려요.</p>
        </section>

        <HealthStatus />

        {preview && file ? (
          <section aria-label="선택한 사진" className="space-y-2">
            {/* eslint-disable-next-line @next/next/no-img-element -- 로컬 미리보기(blob URL) */}
            <img src={preview} alt="선택한 사진 미리보기" className="max-h-[50vh] w-full rounded-xl bg-zinc-100 object-contain" />
            <div className="flex items-center justify-between text-sm text-zinc-600">
              <span className="truncate">
                {file.name} · {formatSize(file.size)}
              </span>
              <button type="button" className="shrink-0 font-semibold text-orange-700 underline" onClick={() => albumRef.current?.click()}>
                다시 선택
              </button>
            </div>
          </section>
        ) : (
          <section
            aria-label="사진 업로드 영역"
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              pick(e.dataTransfer.files?.[0]);
            }}
            className={`flex min-h-56 flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed p-6 text-center ${
              dragging ? "border-orange-500 bg-orange-50" : "border-zinc-300 bg-zinc-50"
            }`}
          >
            <span aria-hidden className="text-4xl">
              📷
            </span>
            <p className="font-semibold">사진을 여기에 끌어다 놓으세요</p>
            <p className="text-sm text-zinc-500">JPG·PNG·WEBP · 10MB 이하 · 1장</p>
          </section>
        )}

        {error ? (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            <p className="font-semibold">✕ {error.message}</p>
            <p className="mt-1 text-red-700">다른 사진을 골라 주세요. ({error.name})</p>
          </div>
        ) : null}

        <div className="flex gap-2">
          <SecondaryButton onClick={() => albumRef.current?.click()}>앨범에서 선택</SecondaryButton>
          <SecondaryButton onClick={() => cameraRef.current?.click()}>카메라로 촬영</SecondaryButton>
        </div>
        <input
          ref={albumRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="sr-only"
          aria-label="앨범에서 사진 선택"
          onChange={(e) => {
            pick(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <input
          ref={cameraRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="sr-only"
          aria-label="카메라로 사진 촬영"
          onChange={(e) => {
            pick(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
      </div>

      <BottomBar>
        <PrimaryButton disabled={!file} onClick={start}>
          {file ? "재료 분석" : "사진을 먼저 골라 주세요"}
        </PrimaryButton>
      </BottomBar>

      {overlay ? (
        <ProgressOverlay
          state={overlay}
          keepNote="올린 사진은 그대로 있어요."
          onCancel={() => ctrlRef.current?.abort()}
          onRetry={start}
          onHome={() => {
            setOverlay(null);
            setFile(null);
            setPreview(null);
          }}
        />
      ) : null}
    </main>
  );
}
