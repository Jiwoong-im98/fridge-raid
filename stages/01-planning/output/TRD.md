# 냉장고 레시피 기술 요구사항 정의서 (TRD) v0.1.6

> 시스템 아키텍처 · 로컬 AI 런타임(양자화) · API · 데이터 · 운영
>
> 원본: `references/` 의 docx를 md로 변환. 01-planning 결정(`decisions.md` #1~8)과 03-ai-validation 1차 측정, 06-db-matching 결정, 07-release 결정을 반영한 v0.1.4.

## 0. 문서 관리

### 0.1 문서 목적과 범위

이 문서는 PRD v0.2의 요구사항을 어떻게 구현할지를 정한다. PRD 06장(TRD 요약)을 독립 문서로 확장해 시스템 구성, 로컬 AI 런타임과 양자화 전략, API·데이터 모델, 오류 처리, 테스트 방법을 구현 가능한 수준으로 적는다. 화면 설계(와이어프레임)는 별도 문서에서 다룬다.

PRD의 ID(G, FR, POL, AI, NFR, API, SCR, AC, D)는 그대로 쓰고, 이 문서에서 새로 정하는 기술 결정은 TD-xx, 오류 코드는 ERR-xx로 부여한다. 기존 ID는 바꾸지 않고 추가만 한다.

### 0.2 표기 기준

| 표기 | 의미 |
|---|---|
| (표시 없음) | 확정 기술 결정 |
| 제안 | 작성자 제안. 구현하면서 확정하거나 바꾼다 |
| 가정 | 측정 전 임시 수치. 1주차 측정 후 고친다 |
| D-xx | PRD 09장 미결정 사항과 연결 |

### 0.3 개정 이력

| 버전 | 일자 | 변경 내용 |
|---|---|---|
| v0.1.6 | 2026-12-09 | 08 현행화: 2.2 구성 요소(SCR-08·09, API-08), 2.3 레시피 사진 외부 주소(D-09), 4.2 추천 두 번 부르기(TD-10) 메모, 6.2 후보 계산 규모(1,042개), 6.3 seed 동기화 방식. 활동 다이어그램(`app/docs/architecture.png`) 갱신 |
| v0.1.5 | 2026-12-08 | 08 반영: API-08, recipes 컬럼 4개(category·cook_method·image_url·step_images, 마이그레이션 0003), seed 동기화(파일 기준, id 유지), 공공 레시피 변환(`scripts/convert_foodsafety.py`), 생성 프롬프트 generate_v3·과일·음료 제외(TD-09), API-02 `generate`·`generation_pending` 추가(TD-10, 기본값은 이전과 같음), 과일·음료만 있을 때 생성 조건(양념 축소·과일 요리), 매칭 POL-MATCH-06 |
| v0.1.4 | 2026-12-07 | 07-release 반영: TD-07(D-08 텍스트 모델 미리 불러오기), TD-08(운영 모드 Docker와 개발용 분리), 사설 IP CORS 자동 허용, 사진 30일 자동 삭제(D-05) |
| v0.1.3 | 2026-12-05 | 06-db-matching 반영: D-02·03·04 확정, 재료 비교 규칙(사전 ID → 뒷부분·낱말 일치), 후보 조회는 seed+검수된 AI 레시피 전체를 읽어 계산(50개 규모), 생성 실패 시 DB 결과 반환, 변경 기록 러너(`app/migrations.py`) |
| v0.1.2 | 2026-12-04 | 03-ai-validation 1차 측정 반영: 3.2·3.3·4.2 실측값, D-01 텍스트 모델 확정(exaone3.5:7.8b), Ollama 서버 설정(Flash Attention·KV 캐시 q8_0), 영어 인식 → 영한 변환 → 대응표 밖 이름 미등록 처리(D-06 확정) |
| v0.1.1 | 2026-12-04 | md 변환. 01-planning 결정 반영: LLM 시간 예산(#1), 필수 재료 0개 제외(#2), ERR-08 정상 완료(#3), VRAM 표기(#4), `app/` 구조(#5), 생성 개수 검증(#7) |
| v0.1 | 2026-12-04 | 최초 작성. PRD v0.2 기준. 양자화(Q4) 모델 교대 로드 방식 확정 반영 |

## 1. 기술 개요

### 1.1 한 줄 요약

사진 한 장을 FastAPI가 받아 Ollama의 4비트 양자화 비전 모델(Qwen2.5-VL 3B)로 재료를 인식하고, 사용자가 재료를 확정하면 PostgreSQL 레시피를 재료 일치율로 추천한다. DB 결과가 3개 미만이면 4비트 양자화 7B 텍스트 모델이 부족분을 생성한다. 모든 구성 요소는 개인 PC(Windows 11, RTX 3060 Laptop 6GB)에서 돈다.

### 1.2 설계 원칙

- 로컬 완결. 사진과 추론은 PC 밖으로 나가지 않는다 (NFR-01). 외부 유료 API를 쓰지 않는다.
- 6GB VRAM 우선. 모델 선택, 컨텍스트 길이, 로딩 순서를 모두 VRAM 예산으로 결정한다 (NFR-02). 4비트 양자화 모델을 한 번에 하나만 올린다.
- 결정적인 것은 코드로. 재료 정규화, 일치율, 정렬은 코드가 한다. LLM은 재료 인식(AI-01)과 레시피 생성(AI-03)만 맡는다 (PRD 5.1).
- LLM 출력은 믿지 않는다. Ollama format으로 JSON 스키마를 강제하고, 서버에서 Pydantic으로 다시 검증한다.
- 한 번에 실행. docker compose up 한 번으로 화면·서버·DB가 뜬다 (NFR-04). Ollama만 Windows에 직접 설치한다.

### 1.3 기술 스택

| 영역 | 기술 | 버전 기준 | 선택 이유 |
|---|---|---|---|
| 화면 | Next.js (App Router), TypeScript, Tailwind CSS | Next.js 15 이상 제안 | 현업 표준, 반응형 UI(NFR-06) |
| 서버 | FastAPI, Pydantic v2, SQLAlchemy 2, httpx, Pillow | Python 3.12 제안 | 비동기 HTTP로 Ollama 호출, 자동 API 문서 |
| DB | PostgreSQL | 16 제안 | JSONB(인식 결과·단계 저장), 배열 연산 |
| AI 런타임 | Ollama (Windows 네이티브) | 최신 안정판 | GGUF 양자화 모델 실행, JSON 스키마 출력 |
| 비전 모델 | qwen2.5vl:3b (Q4_K_M) | 약 3.2GB | 6GB에서 여유, 한국어 응답 가능 |
| 텍스트 모델 | exaone3.5:7.8b (Q4_K_M), D-01 | 4.8GB | 후보 3개 중 한국어 품질 1위 (조리 가능 19/20). 비상업 라이선스 |
| 실행 환경 | Docker Desktop (WSL2), Docker Compose | - | NFR-04 |
| 도구 | VS Code, Git, GitHub | - | 개인 개발·포트폴리오 공개 |

## 2. 시스템 아키텍처

### 2.1 구성도

![그림](images/trd/fig01.png)

그림 1. 시스템 구성. 빨간 선이 핵심 제약이다: 컨테이너에서 호스트로 넘어가는 Ollama 호출, 그리고 6GB VRAM.

### 2.2 구성 요소

| 구성 요소 | 실행 위치 | 포트 | 책임 | 호출 대상 |
|---|---|---|---|---|
| frontend (Next.js) | Docker 컨테이너 | 3000 | SCR-01~05·08·09 렌더링, 사진 미리보기·리사이즈 전 검증, 진행 단계 표시(FR-COM-01) | backend |
| backend (FastAPI) | Docker 컨테이너 | 8000 | API-01~06·08 (API-07은 P2), 이미지 검증·리사이즈, 정규화·매칭, Ollama 호출·검증·재시도, 상태 기록 | db, Ollama |
| db (PostgreSQL) | Docker 컨테이너 + 볼륨 pgdata | 5432 | 레시피·재료 사전·분석·추천 저장 | - |
| uploads 볼륨 | Docker 볼륨 (바인드 마운트 제안) | - | 리사이즈된 사진 저장 (POL-IMG-01) | - |
| Ollama | Windows 네이티브 | 11434 | 모델 로드/언로드, 추론, JSON 스키마 출력 | GPU |

### 2.3 네트워크와 경계

- 브라우저는 frontend(3000)에서 화면을 받고, 데이터 요청은 backend(8000)의 /api/*로 보낸다. 화면은 FastAPI만 호출한다 (PRD 6.1).
- backend 컨테이너는 host.docker.internal:11434로 Windows의 Ollama에 접근한다. Docker Desktop은 이 이름을 기본 제공하지만, compose에 extra_hosts: host-gateway를 명시해 Linux에서도 동작하게 한다.
- Ollama는 기본값(127.0.0.1)으로만 열어 둔다. 컨테이너에서 접근이 안 되면 OLLAMA_HOST=0.0.0.0으로 바꾸되 Windows 방화벽에서 외부 접근은 막는다.
- 예외: 공공 레시피 사진은 브라우저가 식품안전나라(`www.foodsafetykorea.go.kr`) 원본 주소에서 직접 불러온다 (D-09). 서버·AI는 외부로 요청하지 않는다. 인터넷이 없으면 사진 자리만 숨긴다.
- CORS는 http://localhost:3000만 허용한다. 모바일 확인 시에는 같은 Wi-Fi의 PC IP를 .env의 CORS_ORIGINS에 추가한다.

### 2.4 기술 결정 기록

| ID | 결정 | 이유 | 대안 |
|---|---|---|---|
| TD-01 | Ollama는 컨테이너가 아니라 Windows에 직접 설치 | WSL2 컨테이너 GPU 패스스루 설정 부담을 없애고 드라이버 문제를 줄인다 | ollama 컨테이너 + NVIDIA Container Toolkit (v2 검토) |
| TD-02 | 모델은 4비트 양자화(Q4_K_M)만 사용 | 6GB VRAM 안에서 7B를 쓸 수 있는 방법. 03 측정: Q4에서도 텍스트 모델은 약 81%만 GPU에 올라간다 (3.3) | CPU 오프로딩(느림), 3B 텍스트 모델(품질 저하) |
| TD-03 | 두 모델을 동시에 올리지 않고 교대 로드 | 가중치 합계 약 7.9GB, Windows 예약 포함 약 8.4GB로 6GB 초과 (#4) | 동시 로드 + 오프로딩 |
| TD-04 | API-01·02는 동기 요청 (응답까지 대기) | MVP 단순화. 화면이 단계 문구와 경과 시간을 직접 표시 (D-07) | SSE 진행 이벤트 (v2) |
| TD-05 | 레시피 매칭은 SQL 후보 조회 + Python 점수 계산 | 레시피 100개 규모에서 충분히 빠르고 테스트가 쉽다 | pgvector 임베딩 검색 (PRD 2.3) |
| TD-06 | Ollama 호출은 동시 1건으로 직렬화 | GPU 1개, 모델 교체 충돌 방지 | 작업 큐 (다중 사용자 시) |
| TD-07 | 인식 후 생성이 필요해 보이면 텍스트 모델을 미리 불러온다 (D-08) | 모델 로드 8~15초를 사용자가 재료를 확인하는 시간에 숨긴다. DB 후보 3개 이상이면 하지 않아 불필요한 교체가 없다 | 항상 미리 로드(VRAM 교체 증가), 로드하지 않음 |
| TD-08 | 공개용 Docker는 운영 모드(빌드 후 실행), 개발용은 `docker-compose.dev.yml`로 분리 | 개발 서버는 다른 기기 접속 시 화면 스크립트를 막고 메모리를 더 쓴다 | 개발 서버 하나로 통일 |
| TD-09 | 레시피 생성 전 과일(레몬·라임 제외)·음료를 입력에서 빼고, 단계에만 나온 재료는 목록에 채운다. 프롬프트 generate_v3 | 07 검토에서 '바나나 간장 볶음' 같은 억지 조합. 프롬프트만으로는 줄지 않음(08 비교: `stages/08-improvements/output/generate/`) | 프롬프트만 수정(v2) |
| TD-10 | 추천은 두 번 부른다: 먼저 `generate=false`로 DB 결과만 받아 결과 화면을 띄우고, 부족분이 있으면(`generation_pending`) 결과 화면이 `generate=true`로 다시 불러 AI 레시피를 채운다. DB 결과가 0개면 재료 확인 화면에서 생성까지 기다린다 | 08 재측정에서 AI 생성 경로만 22~29초. 기다리는 동안 볼 것이 생긴다(첫 결과 0.5초). 새 모델 설치 없이 가능 | 작은 모델(설치·품질 재검증 필요), SSE 스트리밍(한 요청을 길게 열어 두어야 함) |

## 3. 로컬 AI 런타임과 양자화

### 3.1 양자화란

LLM은 수십억 개의 가중치(숫자)로 이루어진다. 원래 가중치 하나는 16비트(FP16, 2바이트)로 저장되므로 7B(약 76억 개) 모델은 약 15GB가 된다. RTX 3060 Laptop의 VRAM은 6GB라 그대로는 올라가지 않는다.

양자화(Quantization)는 가중치를 더 적은 비트로 반올림해 저장하는 방법이다. 4비트로 줄이면 크기가 약 1/3~1/4로 줄고, 대신 반올림 오차만큼 품질이 조금 떨어진다. 이 프로젝트는 크기와 품질의 균형이 좋은 Ollama 기본 형식인 Q4_K_M을 쓴다.

#### 동작 순서

- 묶기. 가중치를 32개씩 한 블록으로 묶는다.
- 스케일 계산. 블록에서 절댓값이 가장 큰 값을 찾아 스케일 s = 최댓값 ÷ 7로 정한다. 4비트 정수는 -8부터 7까지 16칸이다.
- 반올림 저장. 각 가중치를 q = round(w ÷ s)로 바꿔 4비트 정수로 저장하고, 블록마다 s 하나를 16비트로 함께 저장한다. 가중치당 평균 4 + 16/32 = 4.5비트.
- 복원 계산. 추론할 때 w′ = q × s로 되돌려 행렬 곱을 한다. w와 w′의 차이가 양자화 오차다.
실제 Q4_K_M은 블록 안에 작은 블록(K-quant)을 두고 민감한 층 일부를 6비트로 남기는 혼합 방식이라 가중치당 평균 약 4.8비트다. 원리는 같다.

![그림](images/trd/fig02.png)

그림 2. 4비트 양자화. 원래 값(○)이 저장 가능한 16개 눈금(▬) 중 가장 가까운 칸으로 반올림된다. 빨간 선 길이가 오차다. 인터랙티브 버전은 아키텍처 페이지에서 비트 수를 바꿔 볼 수 있다.

### 3.2 모델별 크기와 선택

| 모델 | 작업 | FP16 | Q8_0 | Q4_K_M (사용) | 판단 |
|---|---|---|---|---|---|
| Qwen2.5-VL 3B | AI-01 재료 인식 | 약 7.5GB | 약 4.4GB | 약 3.2GB | Q4 사용. 정확도 미달 시 Q8 시험 가능 (D-06) |
| exaone3.5:7.8b | AI-03 레시피 생성 | 약 15.6GB | 약 8.3GB | 4.8GB | Q4 사용. GPU 약 81% + CPU 나머지 (D-01) |

Q4_K_M 크기는 Ollama 라이브러리 표기, FP16·Q8_0은 매개변수 수 기준 근사치다. 실행 중 메모리는 3.3 실측표를 본다 (`stages/03-ai-validation/output/measurements.md`).

### 3.3 VRAM 예산과 교대 로드

![그림](images/trd/fig03.png)

그림 3. 단계별 VRAM 사용량(가정, 측정 전 그림). 동시 로드는 약 8.4GB로 한도를 넘고, 교대 로드는 인식 약 4.5GB, 생성 약 5.7GB로 6GB 안에 든다. 실측값은 아래 "03 실측" 표를 따른다.

| 단계 | 올라가는 것 | 예상 사용량 | 여유 |
|---|---|---|---|
| 대기 | Windows 화면 예약 | 약 0.5GB | - |
| AI-01 재료 인식 | 비전 3B 가중치 3.2 + 이미지 토큰·작업 0.8 | 약 4.5GB | 약 1.5GB |
| 모델 교체 | 비전 언로드 → 텍스트 로드 | - | 교체 지연 측정 필요 |
| AI-03 레시피 생성 | 텍스트 7B 가중치 4.7 + KV 캐시(num_ctx 4096) 약 0.25 + 작업 약 0.25 | 약 5.7GB | 약 0.3GB (빠듯) |

#### 03 실측 (2026-12-04)

| 단계 | ollama ps | nvidia-smi | 비고 |
|---|---|---|---|
| 대기 | - | 3MiB | 화면 출력은 Intel UHD 내장 GPU가 맡아 Windows 예약이 거의 없다. 다만 Ollama가 쓸 수 있다고 보는 VRAM은 5.0GiB |
| AI-01 재료 인식 | 2.76GB, 100% GPU | 4,038MiB | 이미지 처리 포함 |
| AI-03 레시피 생성 | 5.24GB 중 4.25GB GPU (81%) | 4,182MiB | 나머지는 CPU. Flash Attention·KV q8_0 적용 후 |

- 텍스트 모델은 가중치(4.8GB)만으로 Ollama 한도(5.0GiB)에 가까워 GPU에 전부 올릴 수 없다. KV 캐시를 줄이고 num_ctx를 2048로 낮춰도 83%에 그쳤다
- 일부 CPU 실행을 감수한다. 생성 속도 24 tok/s, 요청 평균 23.9초로 60초 예산 안에 든다

#### 운영 규칙

- Ollama 환경 변수: OLLAMA_MAX_LOADED_MODELS=1, OLLAMA_NUM_PARALLEL=1. 새 모델 요청이 오면 이전 모델이 자동으로 내려간다.
- Ollama 환경 변수: OLLAMA_FLASH_ATTENTION=1, OLLAMA_KV_CACHE_TYPE=q8_0. KV 캐시 메모리를 줄여 GPU 적재를 늘린다. 03 측정에서 생성 요청 평균 39초 → 24초, 교체 로드 34.5초 → 8초.
- AI-01 요청은 keep_alive를 짧게(예: "30s", 제안) 둔다. 사용자가 재료를 고치는 동안 비전 모델이 VRAM을 잡고 있지 않게 한다. 다시 분석할 때 재로딩 비용은 감수한다.
- AI-03 요청도 keep_alive를 짧게 두고, 생성이 끝나면 필요 시 keep_alive: 0 요청으로 즉시 내린다.
- AI-03은 num_ctx 4096 이하로 고정한다. 프롬프트는 확정 재료·필터·필요 개수만 넣어 짧게 유지한다.
- 사진은 서버에서 긴 변 1280px로 줄인 뒤 보낸다 (FR-UPL-04). 이미지 토큰 수가 줄어 시간과 VRAM이 함께 준다.
- GPU 메모리 부족이 감지되면(Ollama 오류) 로그를 남기고 ERR-07로 안내한다. 텍스트 모델의 일부 CPU 실행(ollama ps의 CPU 비율)은 정상 상태로 본다 (03 실측).

### 3.4 대안: CPU 오프로딩

오프로딩은 모델의 일부 층을 GPU 대신 시스템 RAM(16GB)과 CPU에서 계산하는 방식이다. 더 큰 모델을 쓸 수 있지만 토큰 생성 속도가 크게 떨어져 G-1(p90 30초)을 맞추기 어렵다. 그래서 기본 구성에서는 쓰지 않는다.

쓰는 경우는 하나다. 1주차 측정에서 3B 비전 모델의 재료 인식 재현율이 70%(G-2)에 못 미치고 프롬프트 개선으로도 해결되지 않을 때, D-06의 두 번째 단계로 Qwen2.5-VL 7B Q4를 일부 오프로딩해 시험한다. 이때 처리 시간 증가를 측정해 품질과 속도 중 무엇을 택할지 결정한다.

### 3.5 Ollama 호출 규격

| 항목 | AI-01 재료 인식 | AI-03 레시피 생성 |
|---|---|---|
| 엔드포인트 | POST /api/chat, stream: false | POST /api/chat, stream: false |
| 모델 | qwen2.5vl:3b (태그는 .env) | .env의 TEXT_MODEL (D-01) |
| 입력 | messages[].images에 base64 사진 1장 + 인식 프롬프트 | 확정 재료, 기본 양념 토글, 필요 개수(1~3), 필터 |
| format | 재료 목록 JSON 스키마 (7.2) | 레시피 배열 JSON 스키마 (7.3) |
| options | temperature 0, num_ctx 4096 (가정) | temperature 0.7, num_ctx 4096 (03 측정으로 확정) |
| keep_alive | "30s" 제안 | "30s" 제안 |
| 시간 예산 | API 요청 한 번에 60초, 모델 로드·재시도 포함 (가정, #1) | API 요청 한 번에 60초, 모델 로드·재시도 포함 (가정, #1) |
| 재시도 | 스키마 위반 시 같은 입력으로 1회 | 스키마 위반·단계 수 이상 시 1회 |

## 4. 처리 흐름

### 4.1 시퀀스

![그림](images/trd/fig04.png)

그림 4. 요청 흐름. 오른쪽 빨간 글자는 그 시점의 analyses.status. 점선은 DB 결과가 3개 미만일 때만 실행된다.

### 4.2 단계별 처리와 시간 예산

| 단계 | 주체 | 처리 | 상태 | 예산 (가정) |
|---|---|---|---|---|
| 1 | 화면→서버 | API-01 사진 전송 (multipart) | - | 1초 |
| 2 | 서버 | 형식·용량 검증, 1280px 리사이즈, 저장, analyses 생성 | 업로드완료 | 1초 |
| 3 | 서버→Ollama | AI-01 호출, JSON 검증, 필요 시 1회 재시도 | 인식중 | 8~12초 (모델 로드 포함). 실측: 요청 p50 2.1초·p90 2.6초 + 콜드 로드 4~8초 |
| 4 | 서버 | AI-02 정규화, 응답 | 확인대기 | <0.5초 |
| - | 사용자 | SCR-03에서 재료 확인·수정 (시간 측정 제외) | 확인대기 | - |
| 5 | 화면→서버 | API-02 확정 재료 전송 | 추천중 | - |
| 6 | 서버→DB | 후보 조회, 일치율 계산·정렬 | 추천중 | <0.5초 |
| 7 | 서버→Ollama | 3개 미만이면 AI-03 생성, 검증, recipes 저장 | 추천중 | 10~15초 (모델 교체 포함). 실측: 평균 23.9초·최대 36.5초 (교체 약 8초 포함) |
| 8 | 서버→화면 | recommendations 저장, 결과 반환 | 추천완료 | <0.5초 |

합계 예상은 20~30초(가정)로 G-1·NFR-03(p90 30초)에 맞춘다. 03 실측으로는 DB만 쓰는 경로가 약 4~13초(모델 콜드 로드 여부에 따라), 생성 경로가 평균 약 26초·최대 약 40초다. 생성 경로는 30초를 넘을 수 있지만 60초 예산(#1) 안에는 든다. 서버는 단계별 소요 시간을 analyses.timings(JSONB)에 기록한다 (NFR-07).

08부터 5~8단계는 두 번에 나눈다 (TD-10): 먼저 `generate=false`로 6·8단계만 처리해 결과 화면을 띄우고(약 0.5초), 결과가 3개 미만이면(`generation_pending`) 결과 화면이 `generate=true`로 다시 불러 7단계를 처리해 카드를 이어서 채운다. DB 결과가 0개면 재료 확인 화면에서 생성까지 기다린다. 또 4단계 뒤 DB 후보가 3개 미만으로 보이면 사용자가 재료를 확인하는 동안 텍스트 모델을 미리 올려 둔다 (D-08, TD-07).

### 4.3 상태 전이

업로드완료 → 인식중 → 확인대기 → 추천중 → 추천완료. 어느 단계든 재시도 후 실패, 타임아웃, Ollama 연결 실패면 오류로 바꾸고 error_code와 failed_step을 기록한다. 오류 후 다시 시도하면 실패한 단계부터 다시 시작한다: 인식 단계 실패는 API-01 재호출, 추천 단계 실패는 저장된 confirmed_json으로 API-02 재호출 (FR-COM-02, AC-11).

## 5. API 명세

공통: 기본 경로 /api, JSON(UTF-8). 오류 응답은 {"error":{"code":"ERR-xx","message":"사용자용 문구","step":"recognize"}} 형식. 상세 스키마는 FastAPI /docs로 관리한다.

| ID | 메서드·경로 | 요청 | 응답 (요약) | 관련 |
|---|---|---|---|---|
| API-01 | POST /api/analyze | multipart: image (JPG·PNG·WEBP, 10MB 이하) | analysis_id, status, ingredients[{name, ingredient_id\|null, quantity, confidence, low_confidence}], model_version, elapsed_ms | FR-UPL, FR-ING-01·02·05, AI-01·02 |
| API-02 | POST /api/recipes/recommend | analysis_id, ingredients[] (확정 이름), basic_seasoning_on(bool), filters{max_time, difficulty, servings} | recommendations[{recipe_id, title, match_rate, cook_time_min, difficulty, missing[], source(seed\|ai), rank}], generated_count | FR-REC-01~04·06, POL-MATCH, POL-GEN, AI-03 |
| API-03 | GET /api/recipes/{id} | - | title, servings, cook_time_min, difficulty, ingredients[{name, amount, is_optional, owned}], steps[], source, model_version | FR-REC-05 |
| API-04 | GET /api/analyses/{id} | - | status, detected, confirmed, recommendations, error | FR-COM-02 |
| API-05 | GET /api/ingredients?q= | q (1자 이상), limit=10 | [{id, name, category}] (이름·aliases 앞부분 일치) | FR-ING-03 |
| API-06 | GET /api/health | - | {server:"ok", db:"ok\|down", ollama:"ok\|down", models:{vision:bool, text:bool}} | FR-COM-03, AC-10 |
| API-07 | GET·POST /api/favorites, GET /api/history | (P2) | (P2) | FR-COM-04~05 |
| API-08 | GET /api/recipes | category?, q?(30자), limit(1~200, 기본 60), offset | {total, categories:[{name,count}], items:[{id,title,category,cook_method,image_url,cook_time_min,difficulty,source}]} | FR-REC-08, SCR-08 |

### 5.1 검증 규칙

- API-01: Content-Type과 파일 시그니처(매직 바이트)를 함께 확인한다. 10MB 초과는 ERR-01, 형식 위반은 ERR-02 (FR-UPL-05, AC-02).
- API-02: 확정 재료 0개면 400 ERR-03 (FR-ING-06, 화면에서도 버튼 비활성 AC-05). 재료 이름은 1~30자, 최대 30개 (제안).
- 같은 analysis_id로 API-02를 다시 부르면 기존 recommendations를 지우고 새로 저장한다 (FR-REC-07).

## 6. 데이터 모델

### 6.1 테이블

| 테이블 | 컬럼 | 비고 |
|---|---|---|
| ingredients | id PK, name UNIQUE, aliases TEXT[], category, is_basic_seasoning BOOL | 재료 사전. aliases에 GIN 인덱스 (POL-MATCH-02) |
| recipes | id PK, title, description, cook_time_min INT, difficulty (쉬움\|보통\|어려움), servings INT, steps JSONB, source (seed\|ai), model_version, prompt_version, reviewed BOOL, created_at | source=ai는 reviewed=false로 저장, reviewed=true만 재사용 (D-04 확정) |
| recipe_ingredients | recipe_id FK, ingredient_id FK NULL, raw_name, amount, is_optional BOOL | PK(recipe_id, raw_name). 미등록 재료는 ingredient_id NULL |
| analyses | id UUID PK, image_path, status, detected_json JSONB, confirmed_json JSONB, basic_seasoning_on, model_version, prompt_version, timings JSONB, error_code, failed_step, created_at | PRD 3.4 상태 |
| recommendations | analysis_id FK, recipe_id FK, rank, match_rate NUMERIC(4,3), missing_ingredients JSONB | PK(analysis_id, rank) |
| favorites, fridge_items, users | (P2) | MVP 이후 |

### 6.2 매칭 알고리즘 (POL-MATCH)

- 확정 재료 이름을 ingredients.name 또는 aliases와 비교해 ID 집합 H로 바꾼다 (AI-02). 영어 이름은 영한 대응표로 먼저 바꾼다.
- 기본 양념 토글이 켜져 있으면 is_basic_seasoning인 재료를 모두 보유로 본다.
- 후보는 source=seed 또는 reviewed=true인 레시피다 (D-04 확정). 레시피가 적은 동안은 모두 읽어 계산하고(08 기준 1,042개, 매칭 약 0.5초), 수천 개가 되면 아래 SQL로 H의 재료를 포함한 레시피만 가져온다.
- 사전에 없는 이름은 공백 무시 일치, 뒷부분 일치(표고버섯 ↔ 버섯), 띄어 쓴 낱말 일치(다진 마늘 ↔ 마늘)로 비교한다. 앞부분만 같으면 다른 재료다(오이 ↔ 오이피클).
- AI 생성이 실패해도 DB 결과가 있으면 그 결과로 응답하고 `generation_error`, `shortfall`을 담는다.
- 레시피별 필수 재료 R(선택 재료 제외, 토글이 켜져 있으면 기본 양념 제외)에 대해 일치율 = |R ∩ H| ÷ |R|, 부족 재료 = R − H. |R| = 0인 레시피는 후보에서 제외한다 (#2).
- 일치율 ≥ 표시 기준(D-03 확정, 0.5)만 남기고, 일치율 내림차순 → 부족 재료 수 오름차순 → 조리 시간 오름차순으로 정렬해 최대 10개 (POL-MATCH-03·05).
- 결과가 3개 미만이면 3 − n개를 AI-03으로 생성한다 (POL-GEN-01). 생성 레시피도 같은 방식으로 일치율·부족 재료를 계산해 목록 끝에 붙인다.
```sql
-- 후보 조회 (예시)
SELECT r.id FROM recipes r
JOIN recipe_ingredients ri ON ri.recipe_id = r.id
WHERE ri.ingredient_id = ANY(:owned_ids)
  AND (r.source = 'seed' OR r.reviewed)
GROUP BY r.id;
```

### 6.3 seed 데이터

db/seed/에 ingredients.csv(재료 사전 221개, 동의어 포함), recipes.json(직접 작성한 한식 가정식 50개, D-02 확정), recipes_foodsafety.json(식품안전나라 공공 레시피 992개, 08 추가)을 둔다. backend를 시작할 때마다 파일 기준으로 DB에 없는 재료·레시피를 더하고, 같은 제목의 seed 레시피는 id를 유지한 채 내용을 맞춘다 (08부터). 출처와 라이선스는 seed 파일 머리에 기록한다 (PRD 8.3).

## 7. AI 연동 상세

### 7.1 프롬프트 관리

프롬프트는 backend/app/prompts/에 recognize_v1.txt, generate_v1.txt처럼 파일과 버전으로 관리한다. 결과에는 model_version(모델 이름·태그, 예: qwen2.5vl:3b-q4_K_M)과 prompt_version을 저장한다 (PRD 5.4, 8.2 버전 기록 100%). 프롬프트를 바꾸면 PRD 5.6 테스트 세트로 회귀 확인한다.

### 7.2 AI-01 출력 스키마

```jsonc
{ "type": "object", "required": ["ingredients"],
  "properties": { "ingredients": { "type": "array", "maxItems": 30,
    "items": { "type": "object", "required": ["name", "confidence"],
      "properties": {
        "name": { "type": "string" },        // 한국어 재료명
        "quantity": { "type": "string" },    // 예: "2개", "반 통"
        "confidence": { "type": "number", "minimum": 0, "maximum": 1 } } } } } }
```

서버 후처리: 이름 공백·중복 제거, 영한 대응표 변환, confidence 0.5 미만은 low_confidence=true (FR-ING-02). 0개면 빈 배열로 확인대기 상태를 반환한다 (FR-ING-05).

### 7.3 AI-03 출력 스키마

```jsonc
{ "type": "object", "required": ["recipes"],
  "properties": { "recipes": { "type": "array", "minItems": 1, "maxItems": 3,
    "items": { "type": "object",
      "required": ["title", "ingredients", "steps", "cook_time_min", "difficulty", "servings"],
      "properties": {
        "title": { "type": "string" },
        "ingredients": { "type": "array", "items": { "type": "object",
          "required": ["name", "amount"], "properties": {
            "name": { "type": "string" }, "amount": { "type": "string" } } } },
        "steps": { "type": "array", "items": { "type": "string" } },
        "cook_time_min": { "type": "integer" },
        "difficulty": { "enum": ["쉬움", "보통", "어려움"] },
        "servings": { "type": "integer" } } } } } }
```

검증: 단계 수가 3~15개가 아니면 1회 재시도 (PRD 5.5). 레시피 수가 요청 개수 N보다 적으면 남은 개수만큼 1회 재요청하고, 그래도 부족하면 있는 만큼 반환하며 응답에 `shortfall`을 담는다 (#7). 기본 양념이 아닌 필수 재료가 0개인 레시피는 버린다 (#2). 재시도·재요청은 모두 남은 시간 예산 안에서만 한다 (#1). 재료를 정규화해 확정 재료·기본 양념 밖 항목은 부족 재료로 표시한다 (POL-GEN-02). 저장 시 source=ai, reviewed=false (POL-GEN-03, D-04).

### 7.4 프롬프트 제약 (요지)

- AI-01: "사진에 보이는 식재료만 한국어 이름으로. 포장 글자, 그릇, 조리 도구는 제외. 확실하지 않으면 confidence를 낮게."
- AI-03: "아래 재료와 기본 양념만 사용. 정확히 N개. 가정 요리 수준. 한국어." 확정 재료 목록과 필터를 함께 넣는다.

## 8. 저장소·실행 환경

### 8.1 폴더 구조

```text
app/   # 저장소 fridge-raid (작업 폴더 전체) 안의 코드 폴더 (#5)
├── frontend/            # Next.js (app/, components/, lib/api.ts)
├── backend/
│   ├── app/
│   │   ├── api/         # analyze, recipes, ingredients, health 라우터
│   │   ├── services/    # ollama_client, matcher, image, normalizer
│   │   ├── models/      # SQLAlchemy 모델
│   │   ├── schemas/     # 요청·응답·LLM 출력 Pydantic 스키마
│   │   └── prompts/     # recognize_v1.txt, generate_v1.txt
│   └── tests/
├── db/seed/             # ingredients.csv, recipes.json
├── docs/                # 아키텍처 그림, 측정 기록, 회고
├── docker-compose.yml
├── .env.example
└── README.md
```

### 8.2 Docker Compose (골격)

```yaml
services:
  frontend:
    build: ./frontend
    ports: ["3000:3000"]
    environment: [NEXT_PUBLIC_API_BASE_URL=http://localhost:8000]
    depends_on: [backend]
  backend:
    build: ./backend
    ports: ["8000:8000"]
    env_file: .env
    extra_hosts: ["host.docker.internal:host-gateway"]
    volumes: ["./data/uploads:/app/uploads"]
    depends_on: { db: { condition: service_healthy } }
  db:
    image: postgres:16
    env_file: .env
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck: { test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER}"], interval: 5s }
volumes:
  pgdata:
```

### 8.3 환경 변수 (.env.example)

| 변수 | 예시 | 설명 |
|---|---|---|
| OLLAMA_BASE_URL | http://host.docker.internal:11434 | backend → Ollama |
| VISION_MODEL | qwen2.5vl:3b | AI-01 모델 태그 |
| TEXT_MODEL | exaone3.5:7.8b | AI-03 모델 태그 (D-01) |
| OLLAMA_KEEP_ALIVE | 30s | 요청별 keep_alive (제안) |
| LLM_TIMEOUT_SEC | 60 | API 요청 한 번의 AI 처리 전체 예산(모델 로드·재시도 포함). 화면 타임아웃은 이 값 + 15초 (#1) |
| MAX_UPLOAD_MB | 10 | FR-UPL-01 |
| MIN_MATCH_RATE | 0.5 | D-03 |
| DATABASE_URL, POSTGRES_* | - | DB 접속 |
| CORS_ORIGINS | http://localhost:3000 | 모바일 확인 시 PC IP 추가 |

.env, data/uploads/, 모델 파일은 .gitignore에 넣는다 (NFR-05, POL-IMG-03).

### 8.4 Windows 호스트 준비 (README에 안내)

- NVIDIA 드라이버 최신화, Docker Desktop(WSL2 백엔드) 설치.
- Ollama 설치 후 환경 변수 OLLAMA_MAX_LOADED_MODELS=1, OLLAMA_NUM_PARALLEL=1, OLLAMA_FLASH_ATTENTION=1, OLLAMA_KV_CACHE_TYPE=q8_0 설정, Ollama 재시작.
- ollama pull qwen2.5vl:3b, ollama pull exaone3.5:7.8b. 모델 합계 약 8GB (디스크 259GB 여유).
- cp .env.example .env → docker compose up --build → http://localhost:3000. 목표: 새 PC 30분 이내 (G-6).

## 9. 비기능 요구사항 대응

| NFR | 요구 | 설계 대응 | 검증 |
|---|---|---|---|
| NFR-01 | 로컬 처리 | Ollama 로컬 호출만 존재, 외부 AI SDK 의존성 없음 | 의존성 목록 점검, 네트워크 차단 상태에서 전체 흐름 실행 |
| NFR-02 | 6GB VRAM | Q4_K_M, 교대 로드, MAX_LOADED_MODELS=1, num_ctx 4096 | nvidia-smi 최대 사용량 기록 |
| NFR-03 | p90 30초 | 1280px 리사이즈, 짧은 프롬프트, DB 우선 | 5.6 테스트 세트 20장 단계별 시간 |
| NFR-04 | compose 한 번 | healthcheck·depends_on, seed 자동 적재 | AC-12 새 PC 실행 |
| NFR-05 | .env 관리 | .env.example만 커밋 | git 이력 점검 |
| NFR-06 | 모바일 | Tailwind 반응형, accept="image/*" capture | 모바일 브라우저 실기기 확인 |
| NFR-07 | 로그 | JSON 로그: analysis_id, step, elapsed_ms, model, error_code | 로그로 단계별 p90 계산 |

## 10. 오류 처리

| 코드 | 상황 | HTTP | 사용자 안내 | 관련 |
|---|---|---|---|---|
| ERR-01 | 사진 10MB 초과 | 413 | 10MB 이하 사진을 올려 주세요 | FR-UPL-05 |
| ERR-02 | 허용 밖 형식 | 415 | JPG·PNG·WEBP만 올릴 수 있어요 | FR-UPL-05 |
| ERR-03 | 확정 재료 0개 | 400 | 재료를 하나 이상 넣어 주세요 | FR-ING-06 |
| ERR-04 | Ollama 연결 실패 | 503 | AI 서버에 연결할 수 없어요 + 실행 방법 | AC-10 |
| ERR-05 | LLM JSON 2회 연속 위반 | 502 | 인식(추천)에 실패했어요. 다시 시도 | PRD 5.5 |
| ERR-06 | 요청 시간 예산(60초) 초과 | 504 | 시간이 너무 오래 걸려요. 다시 시도 | PRD 4.6 |
| ERR-07 | GPU 메모리 부족 | 503 | AI 모델을 올리지 못했어요 + 다른 GPU 앱 종료 안내 | NFR-02 |
| ERR-08 | 추천 0건 + 생성 실패 (안내 코드, 오류 상태 아님) | 200 (빈 목록, `empty_reason: "no_match"`) | 추천할 레시피를 찾지 못했어요 + 재료 수정 | FR-REC-07 |

ERR-08을 뺀 모든 오류는 analyses.status=오류, error_code, failed_step을 기록하고, 서버 프로세스는 계속 동작한다 (AC-10). 화면은 입력한 재료를 유지한다 (AC-11). ERR-08은 status=추천완료로 기록하고 화면은 SCR-04 빈 상태를 보여 준다 (#3).

## 11. 테스트·검증

| 종류 | 대상 | 방법 |
|---|---|---|
| 단위 | matcher, normalizer, 스키마 검증 | pytest. 일치율·정렬(AC-08), 기본 양념 토글, 동의어 |
| API | API-01~06 | pytest + httpx. Ollama는 가짜 클라이언트로 대체해 재시도·타임아웃·연결 실패(ERR-04~06) 확인 |
| AI 품질 | AI-01, AI-03 | PRD 5.6 테스트 세트 20장, 생성 10건. 스크립트로 재현율·정밀도·시간 기록 (docs/measurements.md) |
| 성능 | 전체 흐름 | 20장 반복, 단계별 p50·p90, nvidia-smi 최대 VRAM, 모델 교체 시간 |
| 인수 | AC-01~12 | 수동 체크리스트. AC-07은 로그로 AI-03 미호출 확인 |
| E2E (제안) | SCR-01~05 | Playwright로 업로드 → 추천 → 상세 1개 시나리오 |

## 12. 리스크·미결정 사항 연결

| 항목 | 기술 영향 | 대응 |
|---|---|---|
| D-01 텍스트 모델 | VRAM 여유 0.3GB, 생성 시간 | **확정 (03)**: exaone3.5:7.8b. GPU 약 81% 적재, 생성 평균 23.9초. num_ctx 2048은 효과 없어 4096 유지 |
| D-06 인식 정확도 | G-2 미달 | 프롬프트 개선 → Q8 → 7B 비전 + 오프로딩 시험 (3.4) → 수정 화면 의존. **확정 (03)**: 프롬프트 개선 단계에서 해결 — 영어로 인식(`recognize_v3`) 후 `en_ko.py`로 한국어 변환, 대응표 밖 이름은 미등록 처리. 40장 재현율 83%, 오인식 21% |
| D-07 진행 상태 | UX | MVP는 동기 요청 + 화면 타이머. v2에서 SSE |
| 모델 교체 지연 | G-1 | keep_alive 값별 측정. **D-08 (07)**: DB 후보가 3개 미만일 때만 확인대기 중에 AI-03 모델을 미리 로드한다 (TD-07). 같은 사진 추천 38.0초 → 24.2초 |
| Windows 화면 VRAM | 여유 감소 | 외장 모니터·브라우저 하드웨어 가속 사용량 측정, README에 권장 설정 |

다음 개정(v0.2): 1주차 측정값으로 3.2·3.3·4.2 표 수치 확정 (v0.1.2에서 1차 반영), D-01 모델명 확정·D-06 확정 (v0.1.2 완료), ERR 목록 보완.
