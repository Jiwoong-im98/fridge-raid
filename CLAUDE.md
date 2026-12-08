# FridgeRaid (냉장고 레시피)

냉장고 재료 사진 한 장으로 지금 만들 수 있는 요리를 추천하는 웹 앱. 개인 사이드 프로젝트·포트폴리오용.

## 작업 방식: ICM (Interpretable Context Methodology)
- 작업은 `stages/` 아래 번호 순서대로 진행한다. 앞 단계의 `output/`이 다음 단계의 입력이다.
- 작업을 시작하면 먼저 루트 `CONTEXT.md`로 현재 단계를 확인하고, 그 단계의 `CONTEXT.md`만 따른다.
- 단계 `CONTEXT.md`에 적힌 입력 외의 파일은 읽지 않는다. 필요하면 사용자에게 묻는다.
- 단계가 끝나면 검증 기준을 확인하고 사용자 승인 후 다음 단계로 넘어간다. 루트 `CONTEXT.md`의 현재 단계를 갱신한다.

## 폴더
| 경로 | 역할 |
|---|---|
| `CONTEXT.md` | 단계 라우팅, 현재 진행 상태 |
| `references/` | 모든 단계 공통 원본 자료 (PRD·TRD·화면정의서 등). 수정하지 않는다 |
| `stages/NN-*/CONTEXT.md` | 단계 계약: 입력·할 일·출력·검증 |
| `stages/NN-*/references/` | 그 단계에서만 쓰는 자료 |
| `stages/NN-*/output/` | 그 단계 산출물 (문서·측정 기록·리포트) |
| `app/` | 실제 소스 코드 (TRD 8.1 구조). 여러 단계가 함께 만든다 |

## 고정 제약 (PRD·TRD 확정 사항)
- 스택: Next.js(App Router, TS, Tailwind) · FastAPI · PostgreSQL · Docker Compose · Ollama(Windows 네이티브)
- 전부 로컬 실행. 외부 유료 AI API 사용 금지 (NFR-01)
- 개발 PC: Windows 11, RTX 3060 Laptop 6GB VRAM, RAM 16GB. 모델은 Q4_K_M, 한 번에 하나만 로드 (NFR-02, TD-02·03)
- 문서 ID(G, FR, POL, AI, NFR, API, SCR, AC, D, TD, ERR)는 바꾸지 않고 추가만 한다
- 사진·.env·모델 파일은 커밋하지 않는다

## 저장소
- GitHub 저장소 `Jiwoong-im98/side_project` (2026-12-08 공개, 계획 이름은 `fridge-raid`) = 이 작업 폴더 전체. Docker Compose 프로젝트 이름은 `fridge-raid` 그대로. 화면 표시 이름은 "냉장고 레시피"
- 기준 문서: `stages/01-planning/output/` 의 PRD.md(v0.2.4)·TRD.md(v0.1.4)·SCREENS.md(v0.1.1)·decisions.md

## 언어
- 문서·커밋 메시지·UI 문구: 한국어
- 코드 식별자: 영어
