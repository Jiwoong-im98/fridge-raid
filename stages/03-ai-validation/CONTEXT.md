# 03-ai-validation — 로컬 AI 실측과 모델 결정

## 목적
가장 불확실한 AI 부분을 먼저 측정해, 가정 수치(G-1, G-2, VRAM)를 실측값으로 바꾸고 D-01·D-06을 결정한다.

## 입력
- `stages/01-planning/output/PRD.md` — 5장(AI 동작 명세), 6.7
- `stages/01-planning/output/TRD.md` — 3장(양자화·VRAM), 7장(AI 연동)
- `stages/02-setup/output/setup-log.md`
- `references/` (이 단계 폴더) — 테스트 사진 20장과 정답 재료 목록

## 할 일
1. 테스트 세트 준비: 냉장고·재료 사진 20장 + 사진별 정답 재료 (PRD 5.6)
2. AI-01 재료 인식: 프롬프트 `recognize_v1`, 1280px vs 원본 시간 비교, 재현율·정밀도
3. VRAM·시간 측정: `nvidia-smi`, `ollama ps`, 모델 교체 지연, keep_alive 설정별
4. AI-03 레시피 생성: 7B 후보 2~3개를 같은 프롬프트로 비교 (한국어 품질, 시간, VRAM)
5. 측정 스크립트는 `app/backend/` 또는 `app/docs/`에 둔다

## 출력 (`output/`)
- `measurements.md` — 단계별 시간 p50·p90, VRAM 최대, 재현율·정밀도
- `model-decision.md` — D-01(텍스트 모델), D-06(인식 정확도 대응) 결정과 근거

## 검증
- [x] 재현율 70%(G-2) 달성 여부와 미달 시 대응 결정 — 40장 83%, D-06 확정 (2026-12-05)
- [x] 텍스트 모델 로드 시 VRAM 6GB 이하 확인 — nvidia-smi 4,182MiB (exaone3.5:7.8b, D-01 확정)
- [x] 01-planning의 PRD·TRD 가정 수치를 실측값으로 갱신 — PRD v0.2.2, TRD v0.1.2. 사용자 직접 촬영 사진 재측정은 선택 과제로 남김
