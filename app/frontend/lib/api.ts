/** 환경변수가 없으면 지금 화면을 연 호스트의 8000 포트를 쓴다 (같은 와이파이의 휴대폰에서 PC 주소로 접속할 때) */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  (typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:8000` : "http://localhost:8000");

/** 화면 요청 제한 시간: 서버 예산 60초 + 15초 (decisions #1, SCREENS 가정 7) */
export const CLIENT_TIMEOUT_MS = 75_000;

export type Health = {
  server: "ok";
  db: "ok" | "down";
  ollama: "ok" | "down";
  models: { vision: boolean; text: boolean };
};

export type DetectedIngredient = {
  name: string;
  ingredient_id: number | null;
  quantity: string;
  confidence: number;
  low_confidence: boolean;
};

export type AnalyzeResponse = {
  analysis_id: string;
  status: string;
  ingredients: DetectedIngredient[];
  unregistered: string[];
  model_version: string;
  prompt_version: string;
  elapsed_ms: number;
};

export type Recommendation = {
  recipe_id: number;
  title: string;
  match_rate: number;
  cook_time_min: number;
  difficulty: "쉬움" | "보통" | "어려움" | string;
  servings: number;
  missing: string[];
  source: "seed" | "ai";
  rank: number;
  image_url?: string | null; // D-09
  category?: string | null;
};

export type RecommendResponse = {
  analysis_id: string;
  status: string;
  recommendations: Recommendation[];
  generated_count: number;
  db_count?: number;
  shortfall: number;
  generation_error?: string | null;
  empty_reason: "no_match" | null;
  elapsed_ms: number;
  /** AI 생성을 미뤘고 부족분이 있다 (08). generate=true 로 다시 부르면 채운다 */
  generation_pending?: boolean;
};

export type RecipeDetail = {
  id: number;
  title: string;
  servings: number;
  cook_time_min: number;
  difficulty: string;
  ingredients: { name: string; amount: string; is_optional: boolean; is_basic_seasoning: boolean; owned: boolean | null }[];
  steps: string[];
  source: "seed" | "ai" | string;
  reviewed: boolean;
  model_version: string | null;
  category?: string | null;
  cook_method?: string | null;
  image_url?: string | null; // D-09: 식품안전나라 사진 주소
  step_images?: string[];
  description?: string | null;
};

/** API-08 레시피 둘러보기 (SCR-08) */
export type RecipeCardItem = {
  id: number;
  title: string;
  category: string | null;
  cook_method: string | null;
  image_url: string | null;
  cook_time_min: number;
  difficulty: string;
  source: string;
};
export type RecipeList = { total: number; categories: { name: string; count: number }[]; items: RecipeCardItem[] };

export type AnalysisStatus =
  | "uploaded"
  | "recognizing"
  | "awaiting_confirmation"
  | "recommending"
  | "completed"
  | "failed";

export type AnalysisDetail = {
  id: string;
  status: AnalysisStatus;
  detected: {
    ingredients: { name: string; quantity: string; confidence: number; low_confidence: boolean; ingredient_id: number | null }[];
    unregistered: string[];
  } | null;
  confirmed: { ingredients: string[]; basic_seasoning_on: boolean } | null;
  recommendations: Recommendation[];
  timings: Record<string, number>;
  error: { code: string; message: string; step: string | null } | null;
};

export type IngredientSuggestion = { id: number; name: string; category: string | null };

/** 서버 오류({"error": {...}})와 화면 쪽 실패(연결 실패·75초 초과·취소)를 같은 모양으로 다룬다 */
export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public step: string | null = null,
    public status = 0,
  ) {
    super(message);
  }
}

export const CANCELLED = "CANCELLED";

async function request<T>(path: string, init: RequestInit & { timeoutMs?: number } = {}): Promise<T> {
  const { timeoutMs, signal, ...rest } = init;
  const signals = [signal, timeoutMs ? AbortSignal.timeout(timeoutMs) : undefined].filter(Boolean) as AbortSignal[];
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, { ...rest, signal: signals.length ? AbortSignal.any(signals) : undefined, cache: "no-store" });
  } catch (e) {
    if (signal?.aborted) throw new ApiError(CANCELLED, "요청을 취소했어요");
    if (e instanceof DOMException && e.name === "TimeoutError")
      throw new ApiError("ERR-06", "시간이 너무 오래 걸려요. 다시 시도해 주세요");
    throw new ApiError("NETWORK", "서버에 연결할 수 없어요. 백엔드가 실행 중인지 확인해 주세요");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const err = body?.error;
    if (err) throw new ApiError(err.code, err.message, err.step ?? null, res.status);
    throw new ApiError(`HTTP_${res.status}`, "요청을 처리하지 못했어요. 다시 시도해 주세요", null, res.status);
  }
  return res.json() as Promise<T>;
}

/** API-06 */
export function getHealth(signal?: AbortSignal) {
  return request<Health>("/api/health", { signal });
}

/** API-01 */
export function analyze(file: File, signal?: AbortSignal) {
  const form = new FormData();
  form.append("image", file);
  return request<AnalyzeResponse>("/api/analyze", { method: "POST", body: form, signal, timeoutMs: CLIENT_TIMEOUT_MS });
}

/** API-02 */
export function recommend(
  body: { analysis_id: string; ingredients: string[]; basic_seasoning_on: boolean; generate?: boolean },
  signal?: AbortSignal,
) {
  return request<RecommendResponse>("/api/recipes/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
    timeoutMs: CLIENT_TIMEOUT_MS,
  });
}

/** API-03 */
export function getRecipe(id: number | string, analysisId?: string, signal?: AbortSignal) {
  const q = analysisId ? `?analysis_id=${encodeURIComponent(analysisId)}` : "";
  return request<RecipeDetail>(`/api/recipes/${id}${q}`, { signal });
}

/** API-08 */
export function listRecipes(p: { category?: string; q?: string; limit?: number; offset?: number }, signal?: AbortSignal) {
  const qs = new URLSearchParams();
  if (p.category) qs.set("category", p.category);
  if (p.q) qs.set("q", p.q);
  qs.set("limit", String(p.limit ?? 40));
  qs.set("offset", String(p.offset ?? 0));
  return request<RecipeList>(`/api/recipes?${qs}`, { signal });
}

/** API-04 */
export function getAnalysis(id: string, signal?: AbortSignal) {
  return request<AnalysisDetail>(`/api/analyses/${encodeURIComponent(id)}`, { signal });
}

/** API-05 */
export function searchIngredients(q: string, signal?: AbortSignal) {
  return request<IngredientSuggestion[]>(`/api/ingredients?q=${encodeURIComponent(q)}&limit=8`, { signal });
}
