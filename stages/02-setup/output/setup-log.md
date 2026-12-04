# 02-setup 설치 기록

## 환경 (2026-12-04)
| 항목 | 버전 |
|---|---|
| OS | Windows 11 Home 10.0.22631 |
| GPU | RTX 3060 Laptop 6144MiB, 드라이버 610.62 |
| Docker | 29.5.3, Compose v5.1.4 (Docker Desktop, WSL2) |
| Node | 24.19.0 / npm 11.17.0 (컨테이너: node:24-alpine) |
| Python | 로컬 3.11.9 (테스트용 venv), 컨테이너 3.12-slim |
| Next.js | 16.5.0 (create-next-app, Turbopack, Tailwind 4.3, cacheComponents 켜짐) |
| PostgreSQL | 16 (컨테이너) |
| Ollama | 0.40.20 (winget `Ollama.Ollama`), CUDA 인식 (compute 8.6, cuda_v13) |

## 만든 것
- 루트: `git init -b main`, `.gitignore` (.env, `app/data/`, 테스트 사진, *.gguf, node_modules, .venv)
- `app/docker-compose.yml` — 프로젝트 이름 `fridge-raid`. frontend·backend는 소스 마운트로 hot reload. backend → Ollama는 `host.docker.internal` (extra_hosts host-gateway)
- `app/.env.example` (+ 로컬 `.env` 복사본, 커밋 안 됨)
- backend: FastAPI, `config.py`(pydantic-settings), `db.py`(SQLAlchemy 2 + psycopg3), `services/ollama_client.py`(모델 목록), `api/health.py`(API-06)
- frontend: SCR-01 자리 페이지 + 연결 상태 표시 (`components/HealthStatus.tsx`, `lib/api.ts`)
- 빈 폴더 유지용 `.gitkeep`

## 확인 결과
| 항목 | 결과 |
|---|---|
| backend pytest | 4 passed (health 정상·Ollama down·DB down, 모델 태그 매칭) |
| frontend build·lint·tsc | 통과 |
| `docker compose up --build` | 3개 컨테이너 기동, db healthy |
| http://localhost:8000/docs | 200 |
| http://localhost:3000 | 200 |
| `/api/health` | `{"server":"ok","db":"ok","ollama":"down",...}` — Ollama 미설치 |
| CORS | `Origin: http://localhost:3000` 허용 확인 |
| git 추적 제외 | .env, node_modules, .venv, app/data 모두 제외 확인 |

## 메모 · 막힌 점
- Next.js 16은 `LayoutProps` 같은 전역 타입을 빌드/dev 때 생성한다. `tsc`는 `npm run build` 후에 돌려야 한다.
- Next.js가 `app/frontend/AGENTS.md`를 자동 생성·유지한다 ("이 버전은 학습 데이터와 다르니 `node_modules/next/dist/docs/`를 먼저 읽어라"). 05-frontend에서 지킨다.
- starlette TestClient가 httpx 사용 경고를 낸다. 동작에는 문제없음.
- 처음 compose 실행 때 프로젝트 이름이 폴더명 `app`이라 `name: fridge-raid`를 추가하고 이전 볼륨 `app_pgdata`를 지웠다.

## Ollama 설치 (2026-12-04)
- `winget install --id Ollama.Ollama` → 0.40.20. 로그인 시 자동 실행 바로가기가 생성됨
- 환경 변수는 **사용자 범위**로 설정 (관리자 권한 불필요): `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`. 서버 로그 `server config`에서 둘 다 1로 적용 확인
- 서버는 기본값 127.0.0.1:11434로만 열림. Docker Desktop에서 `host.docker.internal`로 접근 가능 확인 → `OLLAMA_HOST=0.0.0.0` 변경 불필요 (TRD 2.3)
- `ollama pull qwen2.5vl:3b` → 3.2 GB (ID fb90415cde1e)
- 최종 `/api/health`: `{"server":"ok","db":"ok","ollama":"ok","models":{"vision":true,"text":false}}` — text는 D-01 결정 후

### 막힌 점
- 설치 직후 트레이 앱을 강제 종료·재시작했더니 앱이 서버 프로세스를 다시 띄우지 못함 (`server.log` 비어 있음, `timeout waiting for Ollama server`). `ollama serve`를 직접 실행해 해결
- PC를 재부팅하면 트레이 앱이 서버를 띄운다. 안 뜨면 작업 표시줄의 Ollama를 종료하고 다시 실행하거나 터미널에서 `ollama serve`

### 03-ai-validation 으로 넘길 측정값 ⚠
- `nvidia-smi` 실제 사용량: **3 MiB / 6144 MiB** (모델 미적재). 화면 출력은 Intel UHD 내장 그래픽이 맡고 RTX 3060은 거의 비어 있다 → TRD 3.3의 "Windows 화면 예약 약 0.5GB" 가정보다 여유가 크다
- 다만 Ollama는 같은 상태에서 **available 5.0 GiB**로 보고한다 (자체 예약분을 뺀 값으로 보임). 모델을 GPU에 다 올릴지는 Ollama가 이 값으로 판단하므로, TRD 3.3의 AI-03 단계(약 5.7GB)는 일부가 CPU로 밀려날 수 있다
- 03에서 `ollama ps`(GPU/CPU 비율)와 nvidia-smi로 실측하고, 필요하면 num_ctx 축소·더 작은 텍스트 모델을 비교한다 (TRD 12장 리스크)
- Ollama 기본 컨텍스트: VRAM 기준 `default_num_ctx=4096`
