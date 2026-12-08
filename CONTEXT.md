# CONTEXT — 단계 라우팅

> 이어서 작업할 때는 먼저 [`WORKLOG.md`](WORKLOG.md)(단계별 결과, 실행 방법, 환경 제약, 남은 일)를 읽는다.

## 현재 단계
**08-improvements** (진행 중 — 2026-12-08 시작). 07은 실사진 확인(NFR-06)만 남기고 08로 이월

## 단계 목록
| 단계 | 목적 | PRD 일정 | 입력 | 출력 | 상태 |
|---|---|---|---|---|---|
| [01-planning](stages/01-planning/CONTEXT.md) | 원본 문서를 md로 정리하고 충돌·누락 해결 | 착수 전 | `references/` | 확정 PRD·TRD·화면정의 md | 완료 (2026-12-04) |
| [02-setup](stages/02-setup/CONTEXT.md) | Docker Compose·FastAPI·Next.js 뼈대, Ollama 설치 | 1주차 | 01 output | 실행되는 뼈대 (`app/`) | 완료 (2026-12-04) |
| [03-ai-validation](stages/03-ai-validation/CONTEXT.md) | 재료 인식·레시피 생성 모델 실측, D-01·D-06 결정 | 1~2주차 | 01·02 output | 측정 기록, 모델 결정 | 완료 (2026-12-05) |
| [04-backend-api](stages/04-backend-api/CONTEXT.md) | API-01~06, 프롬프트, JSON 검증·재시도 | 2주차 | 01·03 output | 동작하는 API | 완료 (2026-12-05) |
| [05-frontend](stages/05-frontend/CONTEXT.md) | SCR-01~05 화면 | 3주차 | 01·04 output | 전체 흐름 화면 | 완료 (2026-12-05, 실기기 전체 흐름은 07에서 재확인) |
| [06-db-matching](stages/06-db-matching/CONTEXT.md) | 테이블, seed 레시피, 일치율 매칭 연결 | 4주차 | 01·04 output | DB 우선 추천 | 완료 (2026-12-05) |
| [07-release](stages/07-release/CONTEXT.md) | 오류 처리 마감, 인수 기준 확인, README·GIF·회고 | 5주차 | 전 단계 output | MVP 공개 | 완료 (2026-12-08, 실사진 확인은 08로 이월) |
| [08-improvements](stages/08-improvements/CONTEXT.md) | 공개 후 개선: 결과 카드 조리 방법 펼치기, 생성 품질, 실사진, OCR | 공개 후 | 07 output | 개선 기록 | 진행 중 (2026-12-08 시작) |

## 라우팅 규칙
- 요청이 어느 단계 일인지 위 표로 판단하고, 해당 단계 `CONTEXT.md`를 연다.
- 현재 단계보다 앞선 단계의 일이면 사용자에게 먼저 확인한다.
- 단계를 마치면 상태를 `완료`로 바꾸고 "현재 단계"를 다음으로 옮긴다.
