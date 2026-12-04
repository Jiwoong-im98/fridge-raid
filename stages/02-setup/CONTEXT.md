# 02-setup — 실행 환경 뼈대

## 목적
`docker compose up` 한 번으로 화면·서버·DB가 뜨고, 서버가 Windows의 Ollama에 접근할 수 있는 상태를 만든다.

## 입력
- `stages/01-planning/output/TRD.md` — 2장(아키텍처), 8장(저장소·실행 환경)

## 할 일
1. `app/`에 TRD 8.1 폴더 구조 생성 (frontend, backend, db/seed, docs)
2. `app/docker-compose.yml` (app/ 에서 실행), `.env.example`, `.gitignore` 작성 (TRD 8.2·8.3)
3. FastAPI 최소 앱 + `GET /api/health` (API-06: server·db·ollama 상태)
4. Next.js 최소 앱 (빈 SCR-01 페이지)
5. Windows에 Ollama 설치, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `qwen2.5vl:3b` 받기 (TRD 8.4) — 사용자가 직접 실행
6. git 초기화

## 출력
- `app/` 뼈대 코드
- `output/setup-log.md` — 설치 과정, 버전, 막힌 점

## 검증
- [x] `docker compose up --build` 후 http://localhost:3000, http://localhost:8000/docs 접속
- [x] `/api/health`가 db·ollama 모두 ok — vision 모델 true (text 모델은 D-01 결정 후)
- [x] `.env`, 사진, 모델 파일이 git에 잡히지 않는다
