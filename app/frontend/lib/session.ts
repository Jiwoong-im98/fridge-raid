/**
 * 분석별 화면 상태를 sessionStorage 에 둔다. 새로고침하면 여기서 먼저 읽고, 없으면 API-04 로 복구한다.
 * 사진 원본은 서버에만 있고(POL-IMG-01), 화면은 작은 썸네일만 보관한다.
 */
import type { RecommendResponse } from "./api";

export type Chip = {
  key: string;
  name: string;
  quantity: string;
  needsCheck: boolean; // 신뢰도 0.5 미만 → '확인 필요' (FR-ING-02)
};

export type AnalysisSession = {
  chips: Chip[];
  unregistered: string[];
  seasoningOn: boolean;
  thumbnail?: string;
  detectedCount?: number;
  result?: RecommendResponse;
  /** 추천 요청 중 새로고침했는지 알기 위한 표시. 있으면 API-04 로 서버 상태를 다시 본다 */
  pending?: "recommend";
};

const prefix = "fridge-raid:analysis:";

export function loadSession(id: string): AnalysisSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = sessionStorage.getItem(prefix + id);
    return raw ? (JSON.parse(raw) as AnalysisSession) : null;
  } catch {
    return null;
  }
}

export function saveSession(id: string, patch: Partial<AnalysisSession>): AnalysisSession {
  const next = { chips: [], unregistered: [], seasoningOn: true, ...loadSession(id), ...patch };
  try {
    sessionStorage.setItem(prefix + id, JSON.stringify(next));
  } catch {
    // 저장 공간이 부족하면 썸네일 없이 다시 저장한다
    const rest = { ...next, thumbnail: undefined };
    try {
      sessionStorage.setItem(prefix + id, JSON.stringify(rest));
    } catch {}
  }
  return next;
}

let seq = 0;
export function chipKey() {
  seq += 1;
  return `c${Date.now().toString(36)}${seq}`;
}

/** 미리보기 사진을 긴 변 240px 썸네일(data URL)로 만든다 */
export async function makeThumbnail(file: File, maxSide = 240): Promise<string | undefined> {
  try {
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    canvas.getContext("2d")?.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close();
    return canvas.toDataURL("image/jpeg", 0.8);
  } catch {
    return undefined;
  }
}
