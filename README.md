<div align="center">

<img src="app/frontend/app/icon.svg" width="96" alt="냉장고 레시피 로고">

# 냉장고 레시피 (FridgeRaid)

**냉장고 사진 한 장으로, 지금 있는 재료로 만들 수 있는 요리를 추천하는 로컬 AI 웹 앱**

AI까지 전부 노트북 한 대(GPU 6GB) 안에서 돌린다. 유료 AI API 호출 0회, 사진은 밖으로 나가지 않는다.

![Next.js](https://img.shields.io/badge/Next.js_16-000000?style=flat-square&logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-000000?style=flat-square&logo=ollama&logoColor=white)

<img src="app/docs/demo.gif" width="300" alt="사진을 올리면 재료를 찾고 레시피를 추천하는 데모">

<sub>데모·캡처 사진: 식품의약품안전처 식품안전나라 「조리식품의 레시피 DB」 '토마토오리볶음' 조리 과정 사진 (공공데이터, 이용허락범위 제한 없음)</sub>

</div>

## 목차

1. [한눈에 보기](#한눈에-보기)
2. [주요 화면](#주요-화면)
3. [기술 스택과 선택 이유](#기술-스택과-선택-이유)
4. [아키텍처](#아키텍처)
5. [트러블슈팅](#트러블슈팅)
6. [테스트와 품질](#테스트와-품질)
7. [실행 방법](#실행-방법)
8. [회고](#회고)
9. [저장소 구성](#저장소-구성)

## 한눈에 보기

| 항목 | 내용 |
|---|---|
| **기간** | 2026.12.04 ~ 2026.12.09 (6일) |
| **인원** | 1인 (기획 정리 · AI 검증 · 백엔드 · 프런트엔드 · DB · 문서) |
| **환경 제약** | 노트북 RTX 3060 **VRAM 6GB** · RAM 16GB · 전부 로컬 실행 |
| **AI 모델** | 재료 인식 `qwen2.5vl:3b` · 레시피 생성 `exaone3.5:7.8b` (둘 다 4비트 양자화) |
| **데이터** | 레시피 1,042개 (직접 작성 50 + 식약처 공공 레시피 992) · 재료 사전 221개 |

### 핵심 성과

| 지표 | 결과 |
|---|---|
| 재료 인식 재현율 | **38% → 83%** (테스트 사진 40장, 목표 70%) |
| 추천 응답 | AI 생성 약 40초 → **DB 매칭 0.03초** (저장된 레시피로 충분하면 AI를 부르지 않음) |
| 첫 결과까지 | 사진 40장 중 34장이 **약 3초** 안에 첫 결과 표시 |
| 사진 → 결과 p90 | 38.5초 → **29.6초** (목표 30초 이내) |
| AI 레시피 품질 | 사람 검토 **20건 중 19건 조리 가능** (모델 3종 비교 후 선정) |
| 테스트 | pytest **86개** + 헤드리스 Chrome 모바일 E2E · 인수 기준 **12/12 통과** |

## 주요 화면

| 시작 화면 | 사진 올리기 | 재료 찾는 중 | 재료 확인 |
|:---:|:---:|:---:|:---:|
| <img src="app/docs/screens/00-splash.jpg" width="180"> | <img src="app/docs/screens/01-upload-preview.jpg" width="180"> | <img src="app/docs/screens/02-recognizing.jpg" width="180"> | <img src="app/docs/screens/03-confirm.jpg" width="180"> |
| 로고 '냉장고 카메라' | 카메라·앨범, 형식·용량 검사 | 단계·경과 시간, 취소 | 칩 수정·삭제·추가, 자동완성 |

| 추천 결과 | AI가 이어서 채우기 | 레시피 상세 | 레시피 둘러보기 |
|:---:|:---:|:---:|:---:|
| <img src="app/docs/screens/04-results.jpg" width="180"> | <img src="app/docs/screens/04-results-generating.jpg" width="180"> | <img src="app/docs/screens/05-detail.jpg" width="180"> | <img src="app/docs/screens/08-browse.jpg" width="180"> |
| 일치율·부족 재료·필터 | 저장된 레시피 먼저, AI는 뒤에 | 재료별 있음·부족 표시 | 분류 탭·검색·사진 카드 |

### 전체 흐름 테스트 영상

더미 사진 한 장으로 실제 앱과 로컬 AI를 모바일 크기에서 처음부터 끝까지 돌려 녹화했다. 사진은 앱이 쓰는 식품안전나라 공공 레시피 데이터에서 가져왔다. AI를 기다리는 구간만 3배로 빨리 감았다(영상에 표시).

https://github.com/user-attachments/assets/b0b70de2-4fa8-488f-a6bb-c5035401815d

<sub>재생이 안 되면 [mp4 파일로 보기](app/docs/test-run.mp4)</sub>

| 항목 | 내용 |
|---|---|
| 더미 사진 | 식품안전나라 '토마토오리볶음' 조리 과정 사진: 도마 위 손질한 채소 7가지 (가지·파프리카·브로콜리·방울토마토·양파·새송이버섯·부추) |
| AI 인식 | 6개 찾음: 파프리카·브로콜리·토마토·양파 맞음 · 가지→애호박, 부추→대파 오인식 · 새송이버섯 못 찾음 |
| 사용자 수정 | 애호박·대파 지우기, 가지·부추 더하기(자동완성) |
| 추천 | 저장된 레시피에서 10개 (1초 이내). 사진의 원래 요리 '토마토오리볶음'도 7위 |
| 걸린 시간 | 재료 인식 약 10초 · 추천 1초 이내 |

## 기술 스택과 선택 이유

| 영역 | 기술 | 왜 골랐나 |
|---|---|---|
| Frontend | Next.js 16 (App Router) · TypeScript · Tailwind | 휴대폰에서 바로 쓰는 웹. 새로고침해도 서버의 분석 상태로 복구 |
| Backend | FastAPI · SQLAlchemy · Pydantic | AI 응답을 스키마로 검증하고 1회 재시도 |
| DB | PostgreSQL 16 | 레시피·재료 사전·동의어·분석 기록 5개 테이블 |
| AI 실행 | Ollama (Windows 직접 설치) | Docker 안 GPU 설정을 피하고, 서버 컨테이너가 `host.docker.internal`로 호출 |
| 모델 운용 | 4비트 양자화 · 한 번에 하나만 로드 | 두 모델을 동시에 올리면 8.4GB로 6GB 초과 → 인식 → 생성 순서로 교대 |
| 배포 | Docker Compose | 새 PC에서 빌드부터 첫 화면까지 67초 |

## 아키텍처

### 한눈에 보는 구조

<img src="app/docs/architecture-overview.png" alt="휴대폰 브라우저, 내 PC 안의 화면·서버·DB(Docker)와 AI(Ollama), 외부 음식 사진의 관계">

| 부분 | 하는 일 | 쓰는 기술 |
|---|---|---|
| 휴대폰 브라우저 | 사진을 올리고, AI가 찾은 재료를 고치고, 레시피를 본다 | 같은 Wi-Fi에서 PC 주소로 접속 |
| 화면 | 화면(페이지)을 만들어 휴대폰에 보낸다 | Next.js |
| 서버 | 사진을 검사하고, 재료 이름을 정리하고, 레시피를 고르고, 필요할 때 AI를 부른다 | FastAPI |
| DB | 레시피 1,042개와 재료 사전, 분석 기록을 저장한다 | PostgreSQL |
| AI | 사진에서 재료를 찾는 모델과 레시피를 쓰는 모델, 두 개를 돌린다 | Ollama (Windows에 직접 설치, GPU 사용) |

화면·서버·DB는 Docker로 묶어 명령 한 번으로 켜고, AI는 GPU를 쓰려고 Windows에 직접 설치했다. 바깥 인터넷으로 나가는 건 레시피 음식 사진을 보여 줄 때뿐이다.

### 사진 한 장이 추천이 되기까지

1. **재료 찾기**: 사진을 올리면 사진 보는 AI가 재료를 찾는다. 이 모델은 영어로 물을 때 더 정확해서 재료 이름을 영어로 받고, 서버가 재료 사전으로 한국어 이름을 붙인다.
2. **사용자가 확인**: AI는 틀릴 수 있어서 찾은 재료를 먼저 보여 주고 사용자가 지우거나 더하게 한다. 레시피가 적게 나올 것 같으면 이 동안 글 쓰는 AI를 미리 준비해 둔다.
3. **저장된 레시피에서 먼저 찾기**: 고친 재료와 절반 이상 겹치는 레시피를 고른다. 3개 이상이면 AI를 부르지 않아 대부분 1초 안에 끝난다.
4. **모자라면 AI가 쓰기**: 3개보다 적으면 결과 화면을 먼저 띄우고, 모자란 개수만큼만 AI가 새로 써서(약 25초) 목록에 이어 붙인다.

GPU 메모리가 6GB라 두 AI 모델을 동시에 올릴 수 없다. 재료 찾기 → 레시피 쓰기 순서로 번갈아 쓴다.

### 전체 흐름 (자세히)

세로 칸은 그 일을 하는 곳, 위에서 아래가 시간 순서다. 빨간 느낌표는 실패할 수 있는 곳이고, 그때 화면이 이유와 다시 할 일을 안내한다.

<img src="app/docs/architecture.png" alt="사용자·화면·서버·AI·DB 다섯 칸으로 나눈 전체 흐름: 사진 고르기부터 재료 확인, 레시피 추천, 상세, 둘러보기까지">

### 화면 이동

<img src="app/docs/navigation.png" alt="버튼별 화면 이동과 브라우저 기록 다이어그램">

화면 왼쪽 위 ‹ 버튼은 두 가지로 동작한다.

- **재료 확인·추천 결과 화면**: 이전 단계 화면으로 **새로 이동**한다. 그래서 휴대폰의 뒤로 가기를 눌러도 이미 끝난 '분석 중' 화면으로 돌아가지 않는다.
- **레시피 둘러보기**: 휴대폰의 뒤로 가기와 **똑같이** 동작한다. 레시피를 보고 돌아오면 고른 분류와 검색어가 그대로 남아 있다.

## 트러블슈팅

<details open>
<summary><b>1. 작은 비전 모델이 한국어 재료 이름을 지어낸다 — 재현율 38% → 83%</b></summary>

- **문제**: 3B 비전 모델에 "재료를 한국어로" 물으니 재현율 38%. 프롬프트 예시 재료를 사진과 상관없이 베끼고, 예시를 빼면 "구이자리" 같은 없는 단어를 만들었다.
- **원인**: 틀린 답을 하나씩 보니 **영어로 답한 사진은 거의 다 맞았다.** 보는 능력은 충분하고 한국어 이름 붙이기가 약했다.
- **해결**: 모델은 영어로만 답하고, 영어 → 한국어는 코드(대응표 120여 개)가 맡는다. 표에 없는 이름은 "미등록"으로 따로 보여 준다.
- **결과**: 재현율 **83%**, 응답 p50 2.1초.

</details>

<details>
<summary><b>2. 추천이 40초 걸린다 — DB 우선 매칭 + 먼저 보여 주기</b></summary>

- **문제**: 모든 추천을 AI가 생성해 37~44초. 목표 30초 초과.
- **해결**:
  - 일치율(가진 필수 재료 ÷ 필수 재료)로 저장된 레시피부터 찾고, 3개 미만일 때만 모자란 수만큼 생성.
  - 추천 API에 `generate` 옵션을 더해 DB 결과로 화면을 먼저 띄우고(0.5초), AI 레시피는 결과 화면에서 이어서 채움.
- **결과**: 흔한 재료는 **0.03초**, 사진 40장 중 34장이 약 3초에 첫 결과.

</details>

<details>
<summary><b>3. 레시피를 20배로 늘렸더니 '딸기 + 우유 → 장어찜'</b></summary>

- **문제**: 공공 레시피 992개를 더하자 필수 재료 2개짜리 레시피가 곁재료 하나만으로 일치율 50%를 넘었다.
- **시도**: "주재료가 없으면 제외"로 막자 계란+대파 결과가 10개 → 3개로 줄었다('계란볶음밥'의 첫 재료는 밥).
- **해결**: 일치율이 기준과 **정확히 같을 때만** 주재료를 요구하도록 좁혔다.
- **배운 점**: 처음의 좋은 숫자(p90 11초)에 엉뚱한 결과가 섞여 있었다. 숫자보다 결과가 맞는지를 먼저 봤다.

</details>

<details>
<summary><b>4. 5배 빠른 작은 모델을 쓰지 않은 이유</b></summary>

- **실험**: 같은 계열 2.4B 모델을 같은 조건(요청 44개)으로 비교. 요청 시간 중앙값 31.3초 → **6.5초**.
- **문제**: 영어가 섞인 레시피 2 → 11개, 새우 요리 3개 모두 **새우를 익히는 단계가 없음**.
- **결정**: 7.8B 유지. 먹는 사람에게 위험한 오류는 안내 문구로 넘길 수 없다. 기다림은 '먼저 보여 주기'로 줄였다.

</details>

<details>
<summary><b>5. 6GB GPU에 언어 모델 고르기 — 19/20 조리 가능</b></summary>

- 7B급 후보 3개(exaone3.5 · qwen2.5 · qwen3)를 같은 재료 8세트로 비교: GPU 적재율, 속도, JSON 통과율, 사람 검토 품질.
- exaone3.5 **19/20**, qwen3 11/20, qwen2.5 5/20(중국어 섞임).
- GPU에 81%만 올라가 느렸던 문제는 Flash Attention + KV 캐시 8비트로 평균 39초 → 23.9초.

</details>

<details>
<summary><b>6. 휴대폰에서 버튼이 안 눌린다</b></summary>

- **원인**: 개발 서버가 다른 주소의 스크립트 요청을 막았고, 서버 CORS는 `localhost`만 허용.
- **해결**: 공개용은 빌드한 운영 모드로 띄우고, 사설 IP(192.168.x.x 등)의 3000 포트만 자동 허용.
- **결과**: PC IP가 바뀌어도 설정 변경 없이 같은 와이파이의 휴대폰에서 바로 접속.

</details>

## 테스트와 품질

- **측정으로 결정**: 모델·프롬프트·OCR 도입 여부를 같은 테스트 사진 40장과 정답 표로 비교한 뒤 결정 (OCR은 효과 없음을 확인하고 넣지 않음).
- **오류 코드 체계**: ERR-01~07 (형식·용량, AI 연결, 응답 형식, 시간 초과, GPU 메모리). 화면이 코드별로 할 일을 안내.
- **자동 테스트**: pytest 86개(가짜 AI 클라이언트로 인식·추천·매칭·오류 검사) + 헤드리스 Chrome으로 모바일 화면 흐름 전체를 실제 AI와 함께 실행.
- **문서 추적**: 요구사항·화면·API·결정에 ID(FR, SCR, API, D, ERR …)를 붙이고 코드 주석·테스트 이름에 같은 ID를 적음.
- **개인정보**: 사진은 1280px로 줄여 저장, 30일 뒤 자동 삭제. 외부로 나가는 요청 없음.

## 실행 방법

```powershell
# 1. Ollama 설치 후 모델 받기 (Windows)
ollama pull qwen2.5vl:3b
ollama pull exaone3.5:7.8b

# 2. 앱 실행 (Docker Desktop 필요)
git clone https://github.com/Jiwoong-im98/fridge-raid.git
cd fridge-raid/app
copy .env.example .env
docker compose up -d --build
```

http://localhost:3000 에서 열고, 같은 와이파이의 휴대폰에서는 `http://<PC IP>:3000` 으로 접속한다. 필요 사양, 측정 결과, 문제 해결은 [`app/README.md`](app/README.md)에 있다.

## 회고

- **작은 모델은 잘하는 일과 못하는 일을 나눠 본다.** 못하는 부분(한국어 이름, 재료 목록 채우기)을 코드로 대신하니 큰 모델 없이 목표를 넘겼다.
- **좋아 보이는 기술보다 측정.** OCR·작은 모델 모두 비교해 보고 넣지 않기로 했다.
- **기다림은 줄이거나, 보여 준다.** 생성 시간을 더 줄일 수 없을 때 화면 흐름을 바꿔 체감 시간을 줄였다.
- **다음 과제**: 실제 집 냉장고 사진으로 재측정, 한국어 포장 사진 OCR 재실험, AI 레시피 검수 화면.

## 저장소 구성

기획부터 공개까지를 단계(stage)로 나눠 진행했다. 각 단계는 앞 단계의 산출물을 입력으로 받아 문서·측정 기록·코드를 남긴다.

| 단계 | 한 일 | 주요 산출물 |
|---|---|---|
| [01 기획](stages/01-planning/output/) | 원본 기획 문서를 정리하고 충돌·누락을 결정 | PRD, TRD, 화면 정의서, 결정 기록 |
| [02 환경](stages/02-setup/output/) | Docker Compose, FastAPI·Next.js 뼈대, Ollama 설치 | 설치 기록 |
| [03 AI 검증](stages/03-ai-validation/output/) | 로컬 모델 실측(사진 40장, 텍스트 모델 3개)과 모델 결정 | 측정 기록, 모델 결정 |
| [04 백엔드](stages/04-backend-api/output/) | API-01~06, 프롬프트, JSON 검증·재시도, 오류 코드 | API 노트 |
| [05 화면](stages/05-frontend/output/) | 화면 SCR-01~05, 새로고침 복구 | 화면 노트 |
| [06 DB 매칭](stages/06-db-matching/output/) | 재료 사전·레시피 seed, 일치율 매칭, DB 우선 추천 | 매칭 노트 |
| [07 공개](stages/07-release/output/) | 인수 기준 확인, 품질 재측정, README, 회고 | 인수 결과, 회고, [포트폴리오 정리](stages/07-release/output/portfolio.md) |
| [08 개선](stages/08-improvements/output/) | 공개 레시피 1,042개, 둘러보기, 먼저 보여 주기, 필터, 작은 모델 비교, 시작 화면·로고 | 개선 기록, 재측정 |

| 위치 | 내용 |
|---|---|
| [`app/`](app/) | 실제 소스 코드 (frontend · backend · Docker Compose) |
| [`CONTEXT.md`](CONTEXT.md) | 단계 규칙과 진행 상황 |
| [`WORKLOG.md`](WORKLOG.md) | 작업 요약 |

## 라이선스

코드와 문서는 [MIT](LICENSE). 앱이 쓰는 AI 모델 두 개(qwen2.5vl:3b, exaone3.5:7.8b)는 각자의 비상업 라이선스를 따르며 저장소에 포함하지 않는다 ([자세히](app/README.md#사용-모델과-라이선스)).
