# 04-backend-api — 서버 API

## 목적
사진 업로드부터 레시피 추천까지 API로 동작하게 만든다. 이 단계에서 추천은 LLM 생성만 쓴다 (DB 매칭은 06).

## 입력
- `stages/01-planning/output/PRD.md` — 4장(기능·정책), 5장(AI)
- `stages/01-planning/output/TRD.md` — 4장(흐름), 5장(API), 7장(AI 연동), 10장(오류)
- `stages/03-ai-validation/output/model-decision.md`

## 할 일
1. API-01 `POST /api/analyze`: 형식·용량·매직 바이트 검증, 1280px 리사이즈, AI-01 호출, 정규화
2. API-02 `POST /api/recipes/recommend`: 우선 AI-03 생성만
3. API-03, API-04, API-05
4. Ollama 클라이언트: format JSON 스키마, Pydantic 재검증, 1회 재시도, 타임아웃, 동시 1건 직렬화 (TD-06)
5. 프롬프트 파일 `app/backend/app/prompts/` 버전 관리
6. 오류 코드 ERR-01~08, analyses 상태 전이·timings 기록

## 출력
- `app/backend/` 코드와 테스트
- `output/api-notes.md` — 구현하며 바뀐 점, 남은 문제

## 검증
- [x] pytest: 가짜 Ollama 클라이언트로 재시도·타임아웃·연결 실패(ERR-04~06) — 43개 통과
- [x] `/docs`에서 사진 → 재료 → 레시피 수동 확인 — 로컬 스택에서 HTTP 스크립트로 확인 (사진 2장). 사용자 `/docs` 확인은 선택
- [x] AC-02, AC-05, AC-10 통과 — AC-05는 서버 쪽(ERR-03)만. 버튼 비활성은 05에서 확인
