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

**[📄 포트폴리오 PDF (5쪽)](stages/08-improvements/output/portfolio/portfolio.pdf)** · [테스트 영상](#전체-흐름-테스트-영상) · [실행 방법](#실행-방법)

<sub>데모·캡처 사진: 식품의약품안전처 식품안전나라 「조리식품의 레시피 DB」 '토마토오리볶음' 조리 과정 사진 (공공데이터, 이용허락범위 제한 없음)</sub>

</div>

## 목차

1. [한눈에 보기](#1-한눈에-보기)
2. [문제와 설계](#2-문제와-설계)
3. [주요 화면](#3-주요-화면)
4. [문제 해결](#4-문제-해결)
5. [검증과 회고](#5-검증과-회고)
6. [실행 방법](#6-실행-방법)
7. [저장소 구성](#7-저장소-구성)

## 1. 한눈에 보기

| 항목 | 내용 |
|---|---|
| **역할** | 1인 개발 (기획 정리 · 모델 검증 · 백엔드 · 프런트엔드 · DB) |
| **기간** | 2026.12.04 ~ 2026.12.09 |
| **환경 제약** | 노트북 RTX 3060 **GPU 6GB** · RAM 16GB · 전부 로컬 실행 |
| **AI 모델** | 재료 인식 `qwen2.5vl:3b` · 레시피 생성 `exaone3.5:7.8b` (둘 다 4비트 양자화) |
| **데이터** | 레시피 1,042개 (직접 작성 50 + 식약처 공공 레시피 992) · 재료 사전 221개 |

| 재료 인식 재현율 | 추천 결과 첫 표시 | 생성 레시피 조리 가능 | 인수 기준 |
|:---:|:---:|:---:|:---:|
| **83%** | **0.5초** | **19 / 20** | **12 / 12** |
| 목표 70%, 한국어로 묻던 방식(38%)을 바꿔서 | 처음엔 AI 생성으로 37~44초 | 모델 3개를 같은 조건으로 비교해 선정 | pytest 86개 + 모바일 E2E 전 흐름 |

- **제약을 설계로 풀었다.** 6GB GPU에 비전·언어 모델을 4비트로 줄여 번갈아 올리고, 유료 AI API는 한 번도 부르지 않는다.
- **작은 모델의 약점은 코드로 메웠다.** 재료는 영어로 인식시키고 한국어 이름은 코드가 붙인다.
- **AI를 덜 부르는 구조.** 공공 레시피를 더해 1,042개를 먼저 맞추고, 모자란 개수만큼만 AI가 쓴다.
- **측정으로 결정했다.** 모델·프롬프트·OCR은 사진 40장 정답표로 비교한 뒤 골랐다.

## 2. 문제와 설계

**왜 만들었나**

- **입력이 귀찮다**: 냉장고에 뭐가 있는지 하나하나 적기 싫다. 사진 한 장이면 충분해야 한다.
- **사진이 밖으로 나간다**: 추천 서비스는 보통 클라우드 AI를 쓴다. 비용이 들고 집 안 사진이 외부로 간다.
- **기술 도전**: 노트북 GPU 6GB 하나로 사진 보는 AI와 글 쓰는 AI를 둘 다 쓸 수 있을까?

**제약을 어떻게 풀었나**

| 제약 | 설계 결정 | 효과 |
|---|---|---|
| **GPU 6GB** | 두 모델을 4비트로 줄이고, 동시에 올리지 않고 번갈아 쓴다 | 7.8B 모델까지 노트북에서 실행 |
| **3B 비전 모델의 한국어 약점** | 재료 이름은 영어로 받고, 영한 대응표(코드)로 한국어를 붙인다 | 재현율 38% → **83%** |
| **레시피 생성이 느림 (약 25초)** | 저장된 레시피 1,042개를 먼저 맞추고, 결과를 먼저 띄운 뒤 모자란 개수만 AI가 채운다 | 첫 결과 **0.5초**, AI 호출 20 → 14건 (사진 39장) |
| **AI는 틀릴 수 있음** | 찾은 재료를 사용자가 고친 뒤 추천. 실패는 오류 코드 7종으로 이유와 할 일을 안내 | 오인식이 있어도 추천은 맞는 재료로 |

**구조**

<img src="app/docs/architecture-overview.png" alt="휴대폰 브라우저, 내 PC 안의 화면·서버·DB(Docker)와 AI(Ollama), 외부 음식 사진의 관계">

화면·서버·DB는 Docker로 묶어 명령 한 번으로 켜고, AI는 GPU를 쓰려고 Windows에 직접 설치했다. 바깥 인터넷으로 나가는 건 공공 레시피 음식 사진을 보여 줄 때뿐이다.

**사진 한 장이 추천이 되기까지**

1. **재료 찾기**: 비전 모델이 영어로 답하면 서버가 재료 사전으로 한국어 이름을 붙인다. 약 10초.
2. **사용자가 확인**: 틀린 재료를 지우고 빠진 재료를 더한다. 이 동안 글 쓰는 모델을 미리 올린다.
3. **저장된 레시피부터**: 재료가 절반 이상 겹치는 레시피를 고른다. 3개 이상이면 AI를 부르지 않는다.
4. **모자라면 AI가**: 결과 화면을 먼저 띄우고, 모자란 개수만큼 AI가 써서(약 25초) 이어 붙인다.

| 영역 | 기술 | 왜 골랐나 |
|---|---|---|
| Frontend | Next.js 16 (App Router) · TypeScript · Tailwind | 휴대폰에서 바로 쓰는 웹. 새로고침해도 서버의 분석 상태로 복구 |
| Backend | FastAPI · SQLAlchemy · Pydantic | AI 응답을 스키마로 검증하고 1회 재시도 |
| DB | PostgreSQL 16 | 레시피·재료 사전·동의어·분석 기록 |
| AI 실행 | Ollama (Windows 직접 설치) | Docker 안 GPU 설정을 피하고, 서버 컨테이너가 `host.docker.internal`로 호출 |
| 배포 | Docker Compose | 준비된 PC에서 빌드부터 첫 화면까지 67초 |

<details>
<summary><b>전체 흐름 그림 (자세히)</b></summary>

세로 칸은 그 일을 하는 곳, 위에서 아래가 시간 순서다. 빨간 느낌표는 실패할 수 있는 곳이고, 그때 화면이 이유와 다시 할 일을 안내한다.

<img src="app/docs/architecture.png" alt="사용자·화면·서버·AI·DB 다섯 칸으로 나눈 전체 흐름: 사진 고르기부터 재료 확인, 레시피 추천, 상세, 둘러보기까지">

</details>

<details>
<summary><b>화면 이동 (‹ 버튼 규칙)</b></summary>

<img src="app/docs/navigation.png" alt="버튼별 화면 이동과 브라우저 기록 다이어그램">

화면 왼쪽 위 ‹ 버튼은 두 가지로 동작한다.

- **재료 확인·추천 결과 화면**: 이전 단계 화면으로 **새로 이동**한다. 그래서 휴대폰의 뒤로 가기를 눌러도 이미 끝난 '분석 중' 화면으로 돌아가지 않는다.
- **레시피 둘러보기**: 휴대폰의 뒤로 가기와 **똑같이** 동작한다. 레시피를 보고 돌아오면 고른 분류와 검색어가 그대로 남아 있다.

</details>

## 3. 주요 화면

| 시작 화면 | 사진 올리기 | 재료 찾는 중 | 재료 확인 |
|:---:|:---:|:---:|:---:|
| <img src="app/docs/screens/00-splash.jpg" width="180"> | <img src="app/docs/screens/01-upload-preview.jpg" width="180"> | <img src="app/docs/screens/02-recognizing.jpg" width="180"> | <img src="app/docs/screens/03-confirm.jpg" width="180"> |
| 로고 '냉장고 카메라' | 카메라·앨범, 형식·용량 검사 | 단계·경과 시간, 취소 | 칩 수정·삭제·추가, 자동완성 |

| 추천 결과 | AI가 이어서 채우기 | 레시피 상세 | 레시피 둘러보기 |
|:---:|:---:|:---:|:---:|
| <img src="app/docs/screens/04-results.jpg" width="180"> | <img src="app/docs/screens/04-results-generating.jpg" width="180"> | <img src="app/docs/screens/05-detail.jpg" width="180"> | <img src="app/docs/screens/08-browse.jpg" width="180"> |
| 일치율·부족 재료·필터 | 저장된 레시피 먼저, AI는 뒤에 | 재료별 있음·부족 표시 | 분류 탭·검색·사진 카드 |

### 전체 흐름 테스트 영상

더미 사진 한 장으로 실제 앱과 로컬 AI를 모바일 크기에서 처음부터 끝까지 돌려 녹화했다(67초). 사진은 앱이 쓰는 식품안전나라 공공 레시피 데이터에서 가져왔다. AI를 기다리는 구간만 3배로 빨리 감았다(영상에 표시).

https://github.com/user-attachments/assets/b0b70de2-4fa8-488f-a6bb-c5035401815d

<sub>재생이 안 되면 [mp4 파일로 보기](app/docs/test-run.mp4)</sub>

| 항목 | 내용 |
|---|---|
| 더미 사진 | 식품안전나라 '토마토오리볶음' 조리 과정 사진: 도마 위 손질한 채소 7가지 (가지·파프리카·브로콜리·방울토마토·양파·새송이버섯·부추) |
| AI 인식 | 6개 찾음: 파프리카·브로콜리·토마토·양파 맞음 · 가지→애호박, 부추→대파 오인식 · 새송이버섯 못 찾음 |
| 사용자 수정 | 애호박·대파 지우기, 가지·부추 더하기(자동완성) |
| 추천 | 저장된 레시피에서 10개 (1초 이내). 사진의 원래 요리 '토마토오리볶음'도 7위 |
| 걸린 시간 | 재료 인식 약 10초 · 추천 1초 이내 |

## 4. 문제 해결

<details open>
<summary><b>1. 작은 비전 모델이 한국어 재료 이름을 지어냈다 — 재현율 38% → 83%</b></summary>

- **원인**: 틀린 답을 하나씩 보니, 프롬프트 예시 재료를 그대로 베끼거나 "구이자리" 같은 없는 말을 만들었다. 그런데 **영어로 답한 사진은 거의 맞았다.** 보는 능력은 충분하고 한국어 이름 붙이기가 약했다.
- **해결**: 모델은 영어로만 답하게 하고, 한국어 변환은 영한 대응표(코드)가 맡았다. 대응표에 없는 이름은 '미등록'으로 따로 보여 준다.

</details>

<details open>
<summary><b>2. 추천할 때마다 AI가 레시피를 새로 써서 느렸다 — 40초 → 첫 결과 0.5초</b></summary>

- **해결**: ① 레시피를 DB에 넣고 일치율(가진 필수 재료 ÷ 필수 재료)로 먼저 고른다. ② 3개 이상이면 AI를 부르지 않는다. ③ 모자라면 결과 화면을 먼저 띄우고 부족분만 AI가 채운다. ④ 생성이 필요해 보이면 재료를 확인하는 동안 모델을 미리 올린다(첫 생성 38 → 24초).
- **결과**: 사진 39장 중 34장이 약 3초 만에 첫 결과를 본다. 사진 → 결과 p90 **29.6초**로 목표(30초) 안.

</details>

<details open>
<summary><b>3. 레시피를 20배로 늘렸더니 엉뚱한 추천이 섞였다 — 50 → 1,042개</b></summary>

- **상황**: 저작권 문제가 없는 식약처 공공 레시피 992개를 변환해 넣자 AI 호출이 20 → 4건으로 줄었다. 그런데 딸기·키위·우유에 '장어찜'이 나왔다. 재료 2개 중 우유만 겹쳐도 50%를 넘었기 때문이다.
- **해결**: 일치율이 기준과 딱 같을 때만 주재료를 요구하도록 규칙을 좁혔다. AI 호출은 14건으로 다시 늘었지만, **좋아 보이는 숫자보다 맞는 결과**를 택했다.

</details>

<details open>
<summary><b>4. 더 빠른 모델이 있었지만 쓰지 않았다 — 5배 빠름 · 미채택</b></summary>

- **비교**: 같은 조건 44건에서 2.4B는 6.5초(7.8B는 31초)로 5배 빨랐다. 그러나 영어가 섞인 레시피가 2 → 11개로 늘고, 새우 요리 3개 모두 익히는 단계가 없었다.
- **결정**: 먹는 사람에게 위험한 오류는 안내 문구로 넘길 수 없다. 7.8B를 유지하고, 기다림은 '먼저 보여 주기'로 줄였다.

</details>

<details>
<summary><b>5. 6GB에 맞는 언어 모델 고르기 — 19 / 20</b></summary>

후보 3개를 같은 재료 8세트·같은 프롬프트로 돌려 GPU 적재율·속도·JSON 통과율·사람 검토 20건으로 비교했다. exaone3.5 19/20, qwen3 11/20, qwen2.5 5/20(중국어 섞임). Flash Attention과 KV 캐시 8비트로 생성 39 → 24초.

</details>

<details>
<summary><b>6. PC에선 되는데 휴대폰에선 버튼이 안 눌렸다</b></summary>

개발 서버가 다른 주소의 화면 스크립트를 막고, 서버는 `localhost`만 허용했다. 공개용은 빌드한 운영 모드로 띄우고, 사설 IP만 자동 허용했다. PC IP가 바뀌어도 설정 없이 바로 접속된다.

</details>

## 5. 검증과 회고

| 목표 (PRD) | 기준 | 결과 | 확인 방법 |
|---|---|---|---|
| **빠른 추천** | 사진 → 결과 p90 30초 | ✅ **29.6초** · 첫 결과 약 3초 | 실제 앱으로 사진 40장 재측정 |
| **인식 품질** | 재현율 70% 이상 | ✅ **83%** (실제 앱 79%) | 사진 40장 정답표와 비교 |
| **추천 충분성** | 결과 3개 이상 100% | ✅ **39/39** | 같은 재측정 |
| **출력 안정성** | AI 응답 JSON 95% 이상 | ✅ **100%** (재시도 0) | 스키마 검사 + 1회 재시도 |
| **요구사항 전체** | 인수 기준 12개 | ✅ **12/12 통과** | pytest 86개 + 헤드리스 Chrome 모바일 E2E |

- **자동 테스트**: pytest 86개는 가짜 AI 클라이언트로 인식·추천·매칭·오류를 검사하고, 헤드리스 Chrome은 모바일 화면 흐름 전체를 실제 AI와 함께 돌린다.
- **개인정보**: 사진은 1280px로 줄여 저장하고 30일 뒤 자동 삭제. 서버·AI는 밖으로 요청하지 않는다.

**한계와 다음 개선**

| 한계 | 다음 |
|---|---|
| AI 생성이 필요하면 여전히 약 25초 | 설정이 맞는 3~4B 한국어 모델, 생성 결과 흘려 보내기 |
| 냉장고 전체 사진은 오인식이 많다 | 칸별 촬영 안내, 사용자 수정 기록으로 대응표 보강 |
| 실제 집 냉장고 사진으로 검증 못 함 | 사용자 사진 5~10장으로 재측정 |
| AI 레시피 검수 화면이 없다 | 검수한 AI 레시피를 다시 추천에 쓰기 |

**배운 점**

- **작은 모델은 잘하는 것과 못하는 것을 나눠 본다.** 못하는 부분을 코드가 맡으면 큰 모델 없이도 목표를 넘긴다.
- **숫자보다 결과를 먼저 본다.** 좋아진 지표 뒤에 엉뚱한 추천이 숨어 있었다.
- **좋아 보이는 기술도 재고 나서 넣는다.** OCR은 같은 40장에서 효과가 없어 넣지 않았다.

## 6. 실행 방법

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

http://localhost:3000 에서 열고, 같은 와이파이의 휴대폰에서는 `http://<PC IP>:3000` 으로 접속한다. 필요 사양, 측정 결과, 개발 방법은 [앱 설명서 `app/README.md`](app/README.md)에 있다.

## 7. 저장소 구성

기획부터 공개까지를 단계(stage)로 나눠 진행했다. 각 단계는 앞 단계의 산출물을 입력으로 받아 문서·측정 기록·코드를 남긴다.

| 단계 | 한 일 | 주요 산출물 |
|---|---|---|
| [01 기획](stages/01-planning/output/) | 원본 기획 문서를 정리하고 충돌·누락을 결정 | PRD, TRD, 화면 정의서, 결정 기록 |
| [02 환경](stages/02-setup/output/) | Docker Compose, FastAPI·Next.js 뼈대, Ollama 설치 | 설치 기록 |
| [03 AI 검증](stages/03-ai-validation/output/) | 로컬 모델 실측(사진 40장, 텍스트 모델 3개)과 모델 결정 | 측정 기록, 모델 결정 |
| [04 백엔드](stages/04-backend-api/output/) | API-01~06, 프롬프트, JSON 검증·재시도, 오류 코드 | API 노트 |
| [05 화면](stages/05-frontend/output/) | 화면 SCR-01~05, 새로고침 복구 | 화면 노트 |
| [06 DB 매칭](stages/06-db-matching/output/) | 재료 사전·레시피 seed, 일치율 매칭, DB 우선 추천 | 매칭 노트 |
| [07 공개](stages/07-release/output/) | 인수 기준 확인, 품질 재측정, README, 회고 | 인수 결과, 회고, [포트폴리오 정리(상세)](stages/07-release/output/portfolio.md) |
| [08 개선](stages/08-improvements/output/) | 공개 레시피 1,042개, 둘러보기, 먼저 보여 주기, 필터, 작은 모델 비교, 시작 화면·로고 | 개선 기록, 재측정, [포트폴리오 PDF](stages/08-improvements/output/portfolio/portfolio.pdf) |

| 위치 | 내용 |
|---|---|
| [`app/`](app/) | 실제 소스 코드 (frontend · backend · Docker Compose) |
| [`CONTEXT.md`](CONTEXT.md) | 단계 규칙과 진행 상황 |
| [`WORKLOG.md`](WORKLOG.md) | 작업 요약 |

## 라이선스

코드와 문서는 [MIT](LICENSE). 앱이 쓰는 AI 모델 두 개(qwen2.5vl:3b, exaone3.5:7.8b)는 각자의 비상업 라이선스를 따르며 저장소에 포함하지 않는다 ([자세히](app/README.md#사용-모델과-라이선스)).
