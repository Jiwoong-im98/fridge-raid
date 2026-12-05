"use client";

import { forwardRef, useEffect, useId, useState } from "react";

import { searchIngredients, type IngredientSuggestion } from "@/lib/api";

/**
 * 재료 이름 자동완성 (FR-ING-03, API-05). 입력 300ms 후 호출한다.
 * 사전에 없거나 API 가 실패해도 입력한 그대로 고를 수 있다 (SCREENS SCR-03 가정 5).
 */
const IngredientInput = forwardRef<
  HTMLInputElement,
  {
    value: string;
    onChange: (v: string) => void;
    onPick: (name: string) => void;
    placeholder?: string;
    label: string;
    pickLabel?: (q: string) => string;
  }
>(function IngredientInput({ value, onChange, onPick, placeholder, label, pickLabel }, ref) {
  const listId = useId();
  // 결과는 어떤 검색어의 결과인지와 함께 둔다. 지금 입력과 다르면 쓰지 않는다
  const [found, setFound] = useState<{ q: string; items: IngredientSuggestion[]; failed: boolean } | null>(null);
  const [active, setActive] = useState(-1);
  const [typed, setTyped] = useState(false); // 직접 입력하기 전에는 목록을 열지 않는다 (수정 시트의 기존 이름)
  const q = typed ? value.trim() : "";
  const items = found?.q === q ? found.items : [];
  const state = found?.q === q ? (found.failed ? "failed" : "done") : "loading";

  useEffect(() => {
    if (!q) return;
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      searchIngredients(q, ctrl.signal)
        .then((r) => {
          setFound({ q, items: r, failed: false });
          setActive(-1);
        })
        .catch(() => {
          if (!ctrl.signal.aborted) setFound({ q, items: [], failed: true });
        });
    }, 300);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [q]);

  const options = [...items.map((i) => i.name)];
  if (q && !options.includes(q)) options.push(q); // 입력 그대로 추가
  const open = q.length > 0;

  function choose(name: string) {
    onPick(name);
    setTyped(false);
    setFound(null);
    setActive(-1);
  }

  return (
    <div className="relative">
      <input
        ref={ref}
        value={value}
        onChange={(e) => {
          setTyped(true);
          onChange(e.target.value);
        }}
        onKeyDown={(e) => {
          if (e.nativeEvent.isComposing) return; // 한글 조합 중 Enter 무시
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setActive((a) => Math.min(options.length - 1, a + 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setActive((a) => Math.max(-1, a - 1));
          } else if (e.key === "Enter" && q) {
            e.preventDefault();
            choose(active >= 0 ? options[active] : q);
          } else if (e.key === "Escape") {
            onChange("");
          }
        }}
        placeholder={placeholder}
        aria-label={label}
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        autoComplete="off"
        maxLength={30}
        className="w-full rounded-xl border border-zinc-300 px-4 py-3 text-base outline-none focus:border-orange-500 focus:ring-2 focus:ring-orange-200"
      />
      {open ? (
        <ul id={listId} role="listbox" className="absolute inset-x-0 top-full z-30 mt-1 max-h-64 overflow-auto rounded-xl border border-zinc-200 bg-white shadow-lg">
          {items.map((it, i) => (
            <li key={it.id} role="option" aria-selected={active === i}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => choose(it.name)}
                className={`flex w-full items-center justify-between px-4 py-3 text-left ${active === i ? "bg-orange-50" : "hover:bg-zinc-50"}`}
              >
                <Highlight text={it.name} q={q} />
                {it.category ? <span className="text-xs text-zinc-500">{it.category}</span> : null}
              </button>
            </li>
          ))}
          {!items.some((i) => i.name === q) ? (
            <li role="option" aria-selected={active === items.length}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => choose(q)}
                className={`w-full px-4 py-3 text-left ${active === items.length ? "bg-orange-50" : "hover:bg-zinc-50"}`}
              >
                <span className="font-semibold">+ &apos;{q}&apos; {pickLabel ? pickLabel(q) : "그대로 추가"}</span>
                {state === "done" && items.length === 0 ? (
                  <span className="block text-xs text-zinc-500">사전에 없는 재료예요. 입력한 그대로 추가할 수 있어요.</span>
                ) : state === "failed" ? (
                  <span className="block text-xs text-zinc-500">재료 목록을 불러오지 못했어요. 입력한 그대로 추가할 수 있어요.</span>
                ) : null}
              </button>
            </li>
          ) : null}
        </ul>
      ) : null}
    </div>
  );
});

function Highlight({ text, q }: { text: string; q: string }) {
  const i = text.indexOf(q);
  if (i < 0 || !q) return <span>{text}</span>;
  return (
    <span>
      {text.slice(0, i)}
      <mark className="bg-transparent font-bold text-orange-700">{text.slice(i, i + q.length)}</mark>
      {text.slice(i + q.length)}
    </span>
  );
}

export default IngredientInput;
