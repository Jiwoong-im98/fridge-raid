/**
 * 저장된 레시피를 먼저 보여 준 뒤 부족분을 AI 로 채운다 (08).
 * 결과 화면을 떠났다 돌아와도 같은 생성을 두 번 부르지 않도록, 분석별로 진행 중인 요청 하나를 유지한다.
 * 실패해도 거부하지 않고 generation_error 를 담은 결과로 끝낸다 (저장된 레시피는 그대로 보인다).
 */
import { ApiError, recommend, type RecommendResponse } from "./api";
import { loadSession, saveSession } from "./session";

const inflight = new Map<string, Promise<RecommendResponse>>();

export function continueGeneration(id: string): Promise<RecommendResponse> | null {
  const running = inflight.get(id);
  if (running) return running;
  const s = loadSession(id);
  if (!s?.result?.generation_pending) return null;
  const before = s.result;
  const p = recommend({ analysis_id: id, ingredients: s.chips.map((c) => c.name), basic_seasoning_on: s.seasoningOn })
    .catch((e): RecommendResponse => ({
      ...before,
      generation_pending: false,
      generation_error: e instanceof ApiError ? e.code : "UNKNOWN",
    }))
    .then((res) => {
      saveSession(id, { result: res });
      return res;
    })
    .finally(() => inflight.delete(id));
  inflight.set(id, p);
  return p;
}
