"use client";

import { useEffect, useRef, useState } from "react";

import type { Chip } from "@/lib/session";

import IngredientInput from "./IngredientInput";
import { PrimaryButton } from "./ui";

/** SCR-03 재료 수정 바텀 시트 (FR-ING-03, SCREENS 가정 3) */
export default function IngredientSheet({
  chip,
  onSave,
  onDelete,
  onClose,
}: {
  chip: Chip;
  onSave: (name: string, quantity: string) => void;
  onDelete: () => void;
  onClose: () => void;
}) {
  const [name, setName] = useState(chip.name);
  const [quantity, setQuantity] = useState(chip.quantity);
  const nameRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    nameRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const trimmed = name.trim();

  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center bg-zinc-900/50" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="재료 수정"
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-3xl rounded-t-2xl bg-white px-5 pt-3 pb-[max(1.25rem,env(safe-area-inset-bottom))] shadow-xl"
      >
        <div aria-hidden className="mx-auto mb-4 h-1.5 w-12 rounded-full bg-zinc-300" />
        <h2 className="mb-4 text-lg font-bold">재료 수정</h2>
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (trimmed) onSave(trimmed, quantity.trim());
          }}
        >
          <div className="space-y-1">
            <span className="text-sm text-zinc-600">이름</span>
            <IngredientInput
              ref={nameRef}
              label="재료 이름"
              value={name}
              onChange={setName}
              onPick={setName}
              pickLabel={() => "로 바꾸기"}
            />
          </div>
          <label className="block space-y-1">
            <span className="text-sm text-zinc-600">수량 (선택)</span>
            <input
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              placeholder="예: 2개, 반 통"
              className="w-full rounded-xl border border-zinc-300 px-4 py-3 outline-none focus:border-orange-500 focus:ring-2 focus:ring-orange-200"
            />
          </label>
          <div className="flex gap-2 pt-2">
            <button
              type="button"
              onClick={onDelete}
              className="min-h-12 flex-1 rounded-xl border border-red-300 font-semibold text-red-700 hover:bg-red-50"
            >
              삭제
            </button>
            <PrimaryButton type="submit" disabled={!trimmed} className="flex-[2]">
              저장
            </PrimaryButton>
          </div>
        </form>
      </div>
    </div>
  );
}
