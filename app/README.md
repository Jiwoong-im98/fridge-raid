# 냉장고 레시피 (FridgeRaid)

냉장고 사진 한 장을 올리면 재료를 찾아 주고, 지금 있는 재료로 만들 수 있는 요리를 추천하는 웹 앱이다.
AI를 포함한 모든 처리를 **내 PC 안에서만** 돌린다. 유료 AI API를 쓰지 않고, 사진은 밖으로 나가지 않는다.

![데모](docs/demo.gif)

<sub>데모 사진: “Tofu Kimchi [두부김치]” by KFoodaddict, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) ([원본](https://www.flickr.com/photos/61056459@N05/9933948566))</sub>

## 무엇을 하나

1. **사진 올리기**: 휴대폰 카메라로 찍거나 앨범에서 고른다. JPG·PNG·WEBP, 10MB 이하.
2. **재료 인식**: 비전 모델(qwen2.5vl:3b)이 사진 속 재료를 영어로 찾고, 코드가 영한 대응표로 한국어 이름을 붙인다.
3. **재료 확인**: 사용자가 칩을 고치고, 지우고, 더한다. 자동완성은 재료 사전 221개와 동의어를 쓴다. 기본 양념(소금·간장 등 10개)은 '있다고 치기' 토글로 다룬다.
4. **추천**: 저장된 레시피 1,042개(직접 작성 50 + 식품안전나라 공공 레시피 992)에서 일치율 50% 이상을 먼저 찾는다. 결과가 3개보다 적을 때만 텍스트 모델(exaone3.5:7.8b)이 모자란 수만큼 새로 만든다. 일치율이 딱 50%면 주재료가 있어야 한다(곁재료만 겹치는 결과 제외). 저장된 레시피를 먼저 보여 주고, AI 레시피는 결과 화면에서 이어서 채운다.
5. **레시피 보기**: 결과는 조리 시간·난이도·인분으로 거를 수 있고, 카드를 누르면 조리 방법이 바로 펼쳐진다. 상세 화면에서는 재료마다 있음·부족·기본 양념을 표시한다.
6. **레시피 둘러보기**: 첫 화면이나 결과 화면에서 저장된 레시피 전체를 반찬·국&찌개·밥·일품 분류와 검색으로 둘러본다. 공공 레시피는 완성 사진과 단계별 사진이 함께 보인다.

## 아키텍처

![활동 다이어그램](docs/architecture.png)

| 구성 | 기술 | 실행 위치 |
|---|---|---|
| 화면 | Next.js 16 (App Router, TypeScript, Tailwind) | Docker |
| 서버 | FastAPI, SQLAlchemy | Docker |
| DB | PostgreSQL 16 | Docker |
| AI | Ollama (qwen2.5vl:3b, exaone3.5:7.8b) | Windows에 직접 설치 (GPU 사용) |

- GPU가 6GB라 두 모델을 동시에 올리지 않는다. 인식 → 생성 순서로 번갈아 올린다.
- DB 결과가 3개 이상이면 AI 생성을 부르지 않는다. 대부분의 요청이 1초 안에 끝난다.
- 인식한 재료로 DB 후보가 모자라 보이면, 사용자가 재료를 확인하는 동안 텍스트 모델을 미리 올린다.
- 실패하면 단계별 오류 코드(ERR-01~07)와 다시 시도 버튼을 보여 준다. 새로고침해도 진행 상태를 서버에서 다시 읽는다.

## 필요 사양

| 항목 | 최소 | 이 프로젝트를 만든 PC |
|---|---|---|
| OS | Windows 10/11 (WSL2) | Windows 11 |
| GPU | NVIDIA 6GB VRAM 이상 | RTX 3060 Laptop 6GB |
| RAM | 16GB | 16GB |
| 디스크 | 모델 약 8GB + Docker 이미지 약 3GB | |
| 소프트웨어 | Docker Desktop, Ollama | Docker 29.5, Ollama 0.40 |

**RAM 16GB는 빠듯하다.** 측정(2026-12-07, 인식 중): 앱 컨테이너 3개는 합쳐 약 190MB로 작고, 큰 몫은 Docker VM(WSL) 약 3GB와 Ollama다. 텍스트 모델은 GPU에 약 81%만 올라가 나머지가 RAM으로 온다. 게임 런처·메신저까지 켜 둔 상태에서는 여유가 0.4GB까지 떨어졌다.
게임 런처·메신저·브라우저 탭을 많이 띄워 두면 모델을 올릴 때 느려지거나 실패할 수 있으니 닫고 쓰는 것을 권한다.

## 실행 방법

### 1. 준비 (처음 한 번)

1. [Docker Desktop](https://www.docker.com/products/docker-desktop/)을 설치하고 실행한다.
2. [Ollama](https://ollama.com/download)를 설치한다. PowerShell에서 `winget install Ollama.Ollama`도 된다.
3. Ollama 환경 변수를 사용자 범위로 넣고 Ollama를 다시 실행한다. GPU 6GB에 모델을 하나씩만 올리기 위한 설정이다.
   ```powershell
   setx OLLAMA_MAX_LOADED_MODELS 1
   setx OLLAMA_NUM_PARALLEL 1
   setx OLLAMA_FLASH_ATTENTION 1
   setx OLLAMA_KV_CACHE_TYPE q8_0
   ```
   작업 표시줄의 Ollama를 종료하고 다시 실행한다. 서버가 안 뜨면 터미널에서 `ollama serve`.
4. 모델을 받는다 (합계 약 8GB).
   ```powershell
   ollama pull qwen2.5vl:3b
   ollama pull exaone3.5:7.8b
   ```

### 2. 실행

```powershell
git clone https://github.com/Jiwoong-im98/fridge-raid.git
cd fridge-raid/app
copy .env.example .env
docker compose up -d --build
```

- 처음 빌드는 몇 분 걸린다. 다 뜨면 브라우저에서 **http://localhost:3000**.
- 첫 화면에 노란 경고가 없으면 서버·DB·AI가 모두 연결된 것이다. 상태는 http://localhost:8000/api/health 에서도 볼 수 있다.
- 처음 실행할 때 DB에 재료 사전과 레시피 1,042개가 자동으로 들어간다. 서버를 켤 때마다 seed 파일과 비교해 새 레시피는 더하고, 바뀐 레시피는 맞춘다.
- 멈추기: `docker compose down` (데이터는 남는다). DB까지 지우기: `docker compose down -v`

### 3. 휴대폰으로 쓰기

PC와 휴대폰이 같은 와이파이에 있으면 휴대폰 브라우저에서 `http://<PC의 와이파이 IP>:3000`으로 연다.
PC의 IP는 PowerShell `ipconfig`의 'Wi-Fi'의 IPv4 주소다. 같은 와이파이의 사설 IP는 따로 설정하지 않아도 허용된다.
처음 접속할 때 Windows 방화벽이 묻으면 '개인 네트워크'에서 허용한다.

## 사용 모델과 라이선스

| 용도 | 모델 | 크기 | 라이선스 |
|---|---|---|---|
| 재료 인식 | [qwen2.5vl:3b](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct) (Q4_K_M) | 3.2GB | Qwen Research License — **비상업** |
| 레시피 생성 | [exaone3.5:7.8b](https://huggingface.co/LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct) (Q4_K_M) | 4.8GB | EXAONE AI Model License — **비상업** |

두 모델 모두 비상업 라이선스다. 이 저장소는 개인 포트폴리오이며, 상업적으로 쓰려면 모델을 바꿔야 한다.
모델은 저장소에 들어 있지 않고 Ollama로 각자 받는다.

- seed 레시피 50개와 재료 사전은 직접 작성했다 (외부 문장 없음). 출처 표기는 `db/seed/` 파일 머리말에 있다.
- 레시피 992개(`db/seed/recipes_foodsafety.json`)는 **식품의약품안전처 「조리식품의 레시피 DB」**(식품안전나라, 공공데이터포털 이용허락범위 제한 없음)를 `backend/scripts/convert_foodsafety.py`로 변환했다. 재료 이름을 사전에 맞추고, 소스·양념 묶음과 드문 재료는 선택 재료로 두었다. 조리 시간·난이도는 조리법으로 추정했다. 사진은 파일을 받지 않고 원본 주소만 저장한다 (D-09).
- 측정에 쓴 테스트 사진은 저장소에 넣지 않았다. 출처·라이선스 목록만 `stages/03-ai-validation/references/manifest.csv`에 있다.

### 이 저장소의 라이선스

| 대상 | 라이선스 |
|---|---|
| 이 저장소의 코드와 문서 (직접 작성한 seed 레시피·재료 사전 포함) | [MIT](../LICENSE) — 출처와 라이선스 문구를 남기면 자유롭게 쓰고 고칠 수 있다 |
| AI 모델 (qwen2.5vl:3b, exaone3.5:7.8b) | 위 표의 각 모델 라이선스 (비상업). 저장소에 포함되지 않는다 |
| 공공 레시피 (`db/seed/recipes_foodsafety.json`) | 공공데이터, 이용허락범위 제한 없음. 출처: 식품의약품안전처 식품안전나라 |
| 데모 사진 (`docs/demo.gif`) | CC BY 2.0, 원저작자 KFoodaddict (맨 위 출처 표기) |

## 품질과 속도 (PRD 8.2)

이 PC에서 03 테스트 사진 40장을 실제 앱 API로 처리해 잰 값이다. 처리 시간은 08(2026-12-08, 레시피 1,042개), 나머지는 07(2026-12-07) 측정. 자세한 표: [08](../stages/08-improvements/output/quality/release_40.md) · [07](../stages/07-release/output/quality/release_40.md)

| 항목 (PRD 8.2) | 기준 | 결과 | 판정 |
|---|---|---|---|
| 재료 인식 재현율 | 70% 이상 | **79%** (99/126) | 통과 |
| 처리 시간 (사진 → 결과, p90) | 30초 이내 | 전체 **29.6초** · DB만 6.8초 · AI 생성 포함 30.5초 (07: 전체 38.5초) | 통과 (여유 적음, 아래) |
| JSON 파싱 성공률 | 재시도 포함 95% 이상 | **100%** (인식 40/40, 생성 20/20, 모두 첫 시도) | 통과 |
| 생성 레시피 품질 | 10건 중 8건 조리 가능 | **9/10** (이번 측정에서 생성된 10건 사람 검토. 03 모델 비교 때 19/20) | 통과 |
| 버전 기록 | 100% | **100%** (분석 40/40, AI 레시피 44/44) | 통과 |
| 결과 3개 이상 (G-3) | 100% | **39/39** (재료 0개 1건은 추천 버튼이 꺼진다) | 통과 |

- 인식 시간: 중앙값 2.4초, p90 7.8초. 08 측정에서 추천 요청 39건 중 25건은 DB만으로 끝났고(중앙값 3.1초), 14건은 AI가 레시피를 만들었다(생성 실패 0건). 07에서는 19건/20건.
- 오인식은 25%(42/165)다. 냉장고 전체 사진에서 많다. 잘못 찾은 재료는 확인 화면에서 지운다.
- 재현율은 03 모델 단독 측정(83%)보다 4%p 낮다. 앱은 사진을 JPEG로 다시 저장하고 출력 길이에 상한을 두는데, 이 차이로 3B 모델의 답이 몇 장에서 달라졌다 (8장 중 6장 감소, 2장 증가).

### 처리 시간 (G-1)

07에서는 전체 p90 38.5초로 기준을 넘었다. 08에서 공공 레시피를 더해 29.6초로 들어왔지만 여유가 적다. AI 생성이 필요한 요청은 여전히 25~30초 걸린다.
- 원인: 레시피 생성 모델(7.8B)이 6GB GPU에 다 들어가지 않아 약 19%를 CPU로 계산한다. 생성 자체가 20~40초 걸린다.
- 대응: DB 결과가 3개 이상이면 생성을 건너뛴다(이번 측정 39건 중 19건, p90 4.9초). 생성이 필요해 보이면 사용자가 재료를 확인하는 동안 모델을 미리 올려 로드 시간을 숨긴다 (D-08: 같은 사진에서 38.0초 → 24.2초). 화면은 단계와 경과 시간을 보여 주고 75초까지 기다린다.
- 08: 저장된 레시피가 1개라도 있으면 결과 화면을 먼저 띄우고 AI 레시피는 이어서 채운다 (TD-10). 08 측정 기준 39건 중 34건이 약 3초에 첫 결과를 본다. 저장된 레시피가 0개인 5건만 생성을 기다린다.
- 남는 방법: 더 작은 한국어 모델, 생성 결과 흘려 보내기(SSE).

## 데이터와 개인정보

- 사진은 서버에서 긴 변 1280px로 줄여 `app/data/uploads/`에 저장하고, **30일이 지나면 자동으로 지운다** (재료·추천 기록은 남는다). 기간은 `.env`의 `PHOTO_RETENTION_DAYS`로 바꾼다.
- 사진·`.env`·모델 파일은 저장소에 커밋하지 않는다.
- 서버는 외부로 요청하지 않는다. PC 안의 Ollama(`host.docker.internal:11434`)만 부른다. 사진·재료가 밖으로 나가지 않는다.
- 예외: 공공 레시피의 사진은 화면(브라우저)이 식품안전나라(`www.foodsafetykorea.go.kr`)에서 직접 불러온다 (D-09). 인터넷이 없으면 사진 자리만 비고 나머지는 그대로 동작한다.

## 알려진 한계

- **AI 생성이 필요한 추천은 30초를 넘을 수 있다.** 재료가 서양식이거나 적으면 DB 결과가 모자라 생성으로 넘어간다 (위 표).
- AI가 인식된 재료를 억지로 다 쓰려다 어색한 레시피(예: 바나나 간장 볶음)를 만들 때가 있다. 'AI 생성' 배지로 구분된다.
- 냉장고 전체 사진은 오인식이 많다. 칸별로 가까이 찍을수록 정확하다. 잘못 찾은 재료는 확인 화면에서 고친다.
- 공공 레시피는 1인분 저염 건강식이라 분량이 g 단위이고, 조리 시간·난이도는 추정값이다.
- AI가 만든 레시피는 검수 전까지 다시 추천하지 않는다. 검수 화면은 없고 DB의 `reviewed`를 직접 바꾼다.

## 개발

```powershell
# 백엔드 코드를 마운트해 고치면 바로 다시 읽기
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d db backend
# 화면은 PC에서 개발 서버로 (휴대폰 접속 허용 포함)
cd frontend; npm ci; npx next dev -H 0.0.0.0 -p 3000
```

| 검사 | 명령 |
|---|---|
| 백엔드 테스트 (pytest, SQLite) | `cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt pytest; .venv\Scripts\python -m pytest -q` |
| 타입·문법 | `cd frontend; npx tsc --noEmit; npx eslint .` |
| 화면 흐름 (모바일 390×844, 헤드리스 Chrome) | `node frontend/scripts/capture-screens.mjs <chrome.exe> <사진.jpg> <출력 폴더>` (스택과 Ollama가 떠 있어야 한다) |

```
app/
├─ frontend/        Next.js 화면 (SCR-01~05)
├─ backend/         FastAPI (API-01~06), 프롬프트, 매칭, 테스트
│  └─ scripts/      측정 스크립트 (03 모델 비교, 07 재측정, OCR 실험)
├─ db/seed/         재료 사전·레시피 seed
├─ docs/            README 그림
└─ docker-compose.yml
```

기획부터 공개까지의 문서(PRD·TRD·화면 정의서·단계별 측정과 결정)는 저장소 루트의 `stages/`에 단계별로 있다.
