# 냉장고 레시피 (FridgeRaid)

냉장고 사진 한 장으로 지금 만들 수 있는 요리를 추천하는 로컬 웹 앱. 개인 사이드 프로젝트이자 포트폴리오다.
AI를 포함한 모든 처리를 내 PC 안에서 돌린다 (Next.js · FastAPI · PostgreSQL · Docker Compose · Ollama).

![데모](app/docs/demo.gif)

- **앱 소개, 실행 방법, 필요 사양, 측정 결과**: [`app/README.md`](app/README.md)
- **아키텍처 그림**: [`app/docs/architecture.png`](app/docs/architecture.png)

## 이 저장소의 구성

기획부터 공개까지를 단계(stage)로 나눠 진행했다. 각 단계는 앞 단계의 산출물을 입력으로 받아 문서·측정 기록·코드를 남긴다.

| 단계 | 한 일 | 주요 산출물 |
|---|---|---|
| [01 기획](stages/01-planning/output/) | 원본 기획 문서를 정리하고 충돌·누락을 결정 | PRD, TRD, 화면 정의서, 결정 기록 |
| [02 환경](stages/02-setup/output/) | Docker Compose, FastAPI·Next.js 뼈대, Ollama 설치 | 설치 기록 |
| [03 AI 검증](stages/03-ai-validation/output/) | 로컬 모델 실측(사진 40장, 텍스트 모델 3개)과 모델 결정 | 측정 기록, 모델 결정 |
| [04 백엔드](stages/04-backend-api/output/) | API-01~06, 프롬프트, JSON 검증·재시도, 오류 코드 | API 노트 |
| [05 화면](stages/05-frontend/output/) | 화면 SCR-01~05, 새로고침 복구 | 화면 노트 |
| [06 DB 매칭](stages/06-db-matching/output/) | 재료 사전·레시피 seed, 일치율 매칭, DB 우선 추천 | 매칭 노트 |
| [07 공개](stages/07-release/output/) | 인수 기준 확인, 품질 재측정, README, 회고 | 인수 결과, 회고 |
| [08 개선](stages/08-improvements/output/) | 공개 후 개선 (결과 카드에서 조리 방법 펼치기 등) | 개선 기록 |

진행 상황과 단계 규칙은 [`CONTEXT.md`](CONTEXT.md), 작업 요약은 [`WORKLOG.md`](WORKLOG.md)에 있다.

## 라이선스

코드와 문서는 [MIT](LICENSE). 앱이 쓰는 AI 모델 두 개는 각자의 비상업 라이선스를 따른다 (자세한 내용은 [`app/README.md`](app/README.md#사용-모델과-라이선스)).
