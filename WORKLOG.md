# WORKLOG — 작업 기록 (이어서 작업할 때 먼저 읽는 파일)

세션이 바뀌거나 대화 기록을 정리한 뒤 이어서 작업할 때 읽는 요약이다. 자세한 근거는 각 단계 `output/` 문서와 git 기록에 있다.
마지막 갱신: 2026-12-08 · 현재 단계: **08-improvements** (07 완료, 실사진은 08로 이월)

## 1. 단계별 결과

| 단계 | 커밋 | 핵심 결과 | 자세한 문서 |
|---|---|---|---|
| 01-planning | d832814 | 원본 docx를 md로 정리. 충돌·누락 결정 #1~8 | `stages/01-planning/output/` (PRD v0.2.3, TRD v0.1.3, SCREENS v0.1.1, decisions.md) |
| 02-setup | d832814 | Docker Compose(db·backend·frontend), FastAPI·Next.js 뼈대, Ollama 설치 | `stages/02-setup/output/` |
| 03-ai-validation | 96400a9 | **D-01** 텍스트 모델 exaone3.5:7.8b(비상업 라이선스, 조리 가능 19/20). **D-06** 비전 qwen2.5vl:3b + recognize_v3(영어 인식) → 영한 대응표, 대응표에 없는 이름은 `unregistered`. 사진 40장: 재현율 83%, 오인식 21% | `measurements.md`, `model-decision.md` |
| 04-backend-api | 19dfe21 | API-01~06, 60초 예산, 오류 ERR-01~07 매핑. 처음 추천(콜드) 50.1초 | `api-notes.md` |
| 05-frontend | 9ba2066 | SCR-01~05. 인식 9.9~20.7초, AI 추천 37~44초. 새로고침 복구(API-04). 스크린샷 23장 | `frontend-notes.md`, `screenshots/` |
| 06-db-matching | fc1978b | seed: 재료 137개, 레시피 50개(직접 작성). DB 우선 매칭, 3개 미만일 때만 AI 생성. **D-02·03(50%)·04(검수된 AI만 재사용) 확정**. pytest 62개. 실제 스택에서 AC-07 확인(32ms) | `matching-notes.md` |

## 2. 실행 방법 (이 PC)

| 구성 | 주소 | 띄우는 법 |
|---|---|---|
| 전체 (운영 모드, 07부터 기본) | 프런트 localhost:3000, 백엔드 localhost:8000 (`/docs`), DB 5432 | `cd app && docker compose up -d --build` |
| 백엔드 개발 (코드 마운트 + `--reload`) | 8000 | `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d db backend` |
| 프런트 개발 | 3000 | 프런트 컨테이너를 멈추고 `cd app/frontend && npx next dev -H 0.0.0.0 -p 3000` |
| Ollama | localhost:11434 | Windows 트레이 앱. 환경변수: MAX_LOADED_MODELS=1, NUM_PARALLEL=1, FLASH_ATTENTION=1, KV_CACHE_TYPE=q8_0 |

- **휴대폰 접속**: 같은 와이파이에서 `http://<PC IPv4>:3000` (2026-12-07 기준 172.30.1.77, 재부팅하면 바뀔 수 있음).
  - 백엔드가 사설 IP의 3000 포트를 자동 허용한다(`CORS_ALLOW_LAN`). IP가 바뀌어도 설정을 고치지 않는다.
  - 프런트는 API 주소를 브라우저 주소의 호스트 + :8000으로 정한다.
- **DB 보기**
  - DBeaver: 연결 '냉장고 레시피 (fridge)', 읽기 전용. 조회용 스크립트는 `Scripts/냉장고레시피_테이블보기.sql`.
  - 비밀번호는 `app/.env`에 있다. Claude는 사용자 허락 없이 `.env`를 읽지 않는다.
- **테스트**
  - `cd app/backend && .venv/Scripts/python.exe -m pytest -q` (72개)
  - 프런트: `npx tsc --noEmit && npx eslint .`
  - 화면 e2e: `node app/frontend/scripts/capture-screens.mjs <chrome.exe> <사진> <출력폴더>` (헤드리스 Chrome + CDP, 모바일 390×844). AC-11은 `capture-ac11.mjs`.
  - PRD 8.2 재측정: `app/backend/scripts/eval_release.py` → `stages/07-release/output/quality/`

## 3. 환경 제약과 주의

- **RAM 16GB가 빠듯하다.**
  - 앱 전체에 약 9~11GB, VS Code와 Claude Code까지 켜면 12~14GB가 든다.
  - 게임·Steam·Discord가 켜져 있으면 RAM이 바닥나서 Claude Code가 백그라운드 dev 서버를 끈다(2026-12-05 발생).
  - 그렇게 꺼지면 상황을 알리고, 사용자가 요청할 때만 다시 띄운다.
- **GPU 6GB**: exaone은 약 81%만 GPU에 올라간다. 모델은 한 번에 하나만 로드한다.
- **Ollama 재시작**: 재시작하면 Apps 창이 뜰 수 있으니 미리 알린다.
- **산출물 복사**: 단계가 끝나면 `stages/<단계>/output`을 바탕화면 `냉장고레시피_산출물\<단계>`에 복사한다. 바탕화면은 OneDrive와 동기화된다.
- **커밋**: 사용자가 요청할 때만 한다. 메시지는 한국어이고 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`을 붙인다. 사진·.env·모델 파일은 커밋하지 않는다.

## 4. 남은 일 (07-release와 그 밖)

**사용자가 정한 다음 할 일 (2026-12-06, 이 순서로)**

1. **OCR 모델을 넣어 인식률이 오르는지 확인**
   - 5절 메모대로 진행한다: 실패 사례 수집 → 원인 분류 → 03 방식 비교 실험(OCR 추가 vs 비전 프롬프트 보강) → 새 결정 ID로 기록.
   - 기준은 03 측정값(재현율 83%, 오인식 21%)이고, 같은 40장으로 비교한다. 결과로 레시피 일치율이 어떻게 바뀌는지도 본다.
   - OCR 패키지 설치는 사용자 승인 후. RAM 여유를 확인한다.
2. **추천 결과에서 레시피 이름을 누르면 조리 방법이 나오게**
   - 현재(05): SCR-04 카드 전체가 링크다. 누르면 SCR-05 상세(재료, 만드는 법)로 이동한다.
   - 사용자가 원하는 동작이 '카드 안에서 바로 펼치기'인지, '상세로 가는데 조리 방법이 먼저 보이기'인지 확인한 뒤 만든다.
3. **실제 음식 사진으로 확인**
   - 사용자가 집 냉장고나 식재료를 휴대폰으로 찍어 전체 흐름을 확인한다.
   - 결과(인식된 재료와 실제 재료, 추천 결과, 걸린 시간)를 기록한다. 1번의 실패 사례 수집, 07의 NFR-06 기록과 함께 쓴다.

이 세 가지는 07 계약(`stages/07-release/CONTEXT.md`)에 없는 추가 범위다. 1·3은 인식 품질 개선, 2는 화면 개선. 07 전에 할지, 07 안에 넣을지 사용자와 정한다.

**실험 1차 결과 (2026-12-06)** — `app/backend/scripts/eval_ocr.py`, 결과는 `stages/03-ai-validation/output/ocr/ocr_v1_40.md`·`.json`·`ocr_raw_40.json`
- 설치: RapidOCR 3.10 + onnxruntime 1.32(MIT), 한국어 PP-OCRv5 mobile 모델(약 44MB). **백엔드 .venv에만** 설치, requirements.txt·Docker에는 아직 안 넣음.
- 방법: 03의 v3 비전 결과(저장된 JSON)를 기준선으로 하고, OCR 글자 중 재료 사전(한글, 낱말 단위·뒷부분 일치)이나 영한 대응표(영어, 3글자 이상)와 맞는 것만 더함. 신뢰도 0.8 이상. 채점은 eval_vision.match(03과 동일).
- 결과: **변화 없음.** 재현율 83%→83%, 오인식 21%→21%, DB 추천 겹침 97/129→97/129. 기준선은 03 값과 정확히 같게 재현됨.
  - 40장 중 글자를 읽은 사진 8장, 재료로 바뀐 사진 2장(m03 레시피 카드, f04 SOYMILK). 그 2장도 비전 모델이 이미 같은 재료를 찾았음.
  - 나머지 읽은 글자는 브랜드·광고 문구(Tropicana, Silk, Low Fat 등)라 규칙에 걸러짐 → 오인식은 늘지 않음.
  - 처리 시간: 장당 중앙값 0.39초(CPU). 부담 없음.
- 해석: 03 사진은 해외 사진이고 대부분 글자 없는 신선식품이라 OCR이 끼어들 곳이 없다. **한국어 포장 식품에서 효과가 있는지는 아직 모른다** → 할 일 3번(직접 찍은 사진)에서 한국 포장(두부, 우유, 고추장, 햄 등)이 보이는 사진으로 다시 돌린다. `--rerun` 없이 실행하면 저장된 OCR 결과를 다시 쓴다.
- 앱 반영은 보류(결정 ID 미부여). 한국 포장 사진에서 효과가 나오면 D-08로 기록하고 recognizer에 붙인다.

**실험 2차 (2026-12-06) — 사진을 기다리며 미리 한 것**
- 한국어 라벨 합성 이미지 10장(03 사진 배경에 맑은 고딕 라벨, 정면·8도 기울임·흐림): **8/10 정확**. 브랜드·광고 문구(풀무원, 서울우유, 태양초, 무농약, 저지방, 매운맛)는 한 번도 재료가 되지 않음. 놓친 2장은 OCR이 글자를 못 읽은 경우(흐린 '콩나물', 기울인 '진라면'). 장당 0.5~1.1초. 스크립트는 저장소 밖(scratchpad)이라 결과만 기록.
  - 사전에서 '스팸'은 '햄'의 동의어라 '햄'으로 나온다(정상).
- `eval_ocr.py --set user` 추가: `stages/03-ai-validation/references/user_photos/`의 사진과 `ground_truth.csv`로 앱과 같은 방식(1280px JPEG + recognize_v3, Ollama 실제 호출)으로 비전을 돌리고 OCR과 비교. 비전·OCR 결과는 저장해 다시 쓴다. 합성 사진 2장으로 끝까지 동작 확인 후 지움(비전 10초·1.7초).
- 사진·인식 원본 결과는 커밋 제외(.gitignore). README와 정답 표만 커밋 대상. 사용 안내는 `user_photos/README.md`.
- **사용자에게 받을 것**: 집에서 찍은 사진 5~10장(한국어 포장 식품 칸 2~4장 포함)과 사진별 실제 재료. → 넣고 `--set user` 한 번이면 결과가 나온다.

**07 진행 상황 (2026-12-07)** — 결과 `stages/07-release/output/`
- 사용자 결정: D-05 30일 자동 삭제, D-08 텍스트 모델 미리 불러오기(새 결정), 07 범위는 실사진 확인만(OCR·결과 목록 조리 방법은 공개 후 개선), AC-12는 이 PC의 깨끗한 환경.
- 코드: `services/retention.py`(D-05), `OllamaClient.warm` + analyze 백그라운드 예약(D-08), 사설 IP CORS, 운영 모드 Dockerfile·compose(+ `docker-compose.dev.yml`). pytest 72개.
- `acceptance.md`: **AC-01~12 전부 통과**. AC-10은 Ollama를 실제로 꺼서 확인(ERR-04, 서버 유지). AC-12는 공개 파일만 새 폴더(`C:ig21ridge-raid-clean`, 남아 있음)에 복사 → 새 볼륨·캐시 없는 빌드 → 67초 만에 health 전부 ok, E2E 통과.
- PRD 8.2 재측정(`quality/release_40.md`): 재현율 79%, 오인식 25%, JSON 100%(재시도 0), 결과 3개 이상 39/39, 생성 품질 9/10(바나나 간장 볶음 부적합), 버전 기록 100%. **G-1 미달**: AI 생성 포함 p90 47.6초 (DB만 4.9초). README에 원인·대응 기록.
- D-08 효과: 같은 사진 추천 38.0초 → 24.2초.
- 문서: `app/README.md`(데모 GIF `app/docs/demo.gif` = k07 두부김치 CC BY 2.0, 출처 표기), 루트 `README.md`, `portfolio.md`, `retrospective.md`. PRD v0.2.4(D-05 확정, D-08 추가), TRD v0.1.4(TD-07·08).
- 바탕화면 `냉장고레시피_산출물`: 포트폴리오 PDF·Word(포트폴리오 + README + 인수 기준 + 회고), 프로젝트 문서 PDF·Word.
- **남은 것**
  - 실제 냉장고 사진 5~10장 (NFR-06): 사용자 사진 필요. `user_photos/`에 넣고 `eval_ocr.py --set user`
  - 05 스크린샷: **저장소에서 빼기로 결정(2026-12-07)**. `git rm --cached` + .gitignore, 로컬 파일은 남김. 2026-12-08 커밋 기록에서도 지움(filter-branch, 이후 커밋 번호가 바뀜). 정리 전 기록은 로컬 태그 `backup/before-history-clean`에만 있고 push하지 않는다
  - 코드 라이선스: **MIT 확정(2026-12-07)**, 저작자 '임지웅'. 루트 `LICENSE`, README 라이선스 항목 추가
  - GitHub: 계정 Jiwoong-im98, 저장소 https://github.com/Jiwoong-im98/fridge-raid 로 공개 (2026-12-08). origin = 이 주소, push는 main만 (백업 태그는 올리지 않음). 올리기 전 커밋 기록에서 05 스크린샷 제거
  - 실제 냉장고 사진: 사용자가 나중에 넣기로 함
  - 사용자 최종 승인 → 커밋 → GitHub 공개

**08 진행 상황 (2026-12-08)** — `stages/08-improvements/output/improvements.md`
- 1번 결과 카드 조리 방법 펼치기 완료 (E2E 확인)
- 2번 생성 품질: 프롬프트 generate_v3 + 과일·음료 제외 + 단계 재료 채우기 (TD-09)
- 3번 공공 레시피: 식품안전나라 992개 추가 → 합계 1,042개, 재료 사전 221개. seed는 서버 시작 때 파일 기준으로 증분·동기화. 재측정: DB만 35/39, AI 호출 20→4건, 사진→결과 p90 38.5→11.1초 (G-1 충족)
- 4번 레시피 둘러보기 SCR-08 · API-08 · D-09(사진은 원본 주소를 브라우저가 불러옴), 마이그레이션 0003. pytest 83개, E2E 통과
- 문서: PRD v0.2.5(FR-REC-08, API-08, SCR-08, D-09), TRD v0.1.5(TD-09), SCREENS v0.1.2
- 커밋 규칙(사용자 요청 2026-12-08): Claude 공동 작성자·세션 줄을 넣지 않는다. 기존 커밋의 해당 줄도 기록에서 지우고 강제 push함(filter-branch --msg-filter, 파일 내용은 그대로, 커밋 번호가 바뀜). 정리 전 기록은 로컬 태그 `backup/before-attribution-clean`에만 있고 push하지 않는다
- 5번 생성 기다림: 저장된 레시피 먼저(0.5초) → 결과 화면에서 AI 부족분 채움 (TD-10, API-02 `generate`). pytest 84개, E2E 통과. 아직 커밋 안 함
- 6번 결과 화면 필터(FR-REC-06), 7번 과일·음료만 있을 때 생성 조건, 8번 POL-MATCH-06(기준선 50% 결과는 주재료 필요). pytest 86개. 재측정: DB만 25/39, AI 14건, p90 29.6초(G-1 간신히). 체감은 34/39가 약 3초에 첫 결과
- 9번 작은 모델 exaone3.5:2.4b 비교: 6.5초(5배 빠름)지만 영어 섞임 11/44, 날새우 레시피 → 채택 안 함, 7.8B 유지. 2.4B는 KV 캐시 q8_0과 안 맞아 측정용 Ollama(포트 11435)로 잼. 모델 파일은 사용자 요청으로 삭제(2026-12-08)
- 10번 시작 화면·로고(SCR-09): 탭마다 한 번 1.2초, 새로고침 때는 안 뜸. 탭 아이콘·헤더도 같은 로고
- 저장소 첫 화면 README를 포트폴리오 형식으로 바꿈(로고·배지·데모 GIF·화면 캡처 8장·아키텍처·화면 이동 다이어그램·트러블슈팅 6건·저장소 구성). 데모 GIF는 새 로고 시작 화면부터 다시 만듦, 캡처는 `app/docs/screens/`. portfolio.md에 화면 이동 규칙·로고·5.12 작은 모델 비교 추가
- 남은 것: 실사진 확인(NFR-06), 한국어 포장 OCR 재시험 — 둘 다 사용자 사진 필요. 사진 폴더 `stages/03-ai-validation/references/user_photos/` + `ground_truth.csv`

**미해결**
- 없는 분석/레시피의 오류 코드: NOT_FOUND로 둘지, ERR-09를 새로 만들지 사용자 답 없음. 현재는 NOT_FOUND.
- SCR-04 필터(P1)는 아직 매칭에 반영하지 않았다.

**선택 과제**
- 쓰지 않는 모델 qwen2.5:7b, qwen3:8b 삭제(약 10GB) — 완료(2026-12-08). 남은 모델은 exaone3.5:7.8b, qwen2.5vl:3b
- 사용자 직접 촬영 사진으로 재측정
- ground_truth 검토

## 5. 재료 인식 개선 메모 (OCR 문의, 2026-12-06)

**현재 방식**: qwen2.5vl:3b가 사진에서 재료 이름을 **영어**로 답한다 → 영한 대응표로 한국어로 바꾼다 → 대응표에 없는 이름은 미등록으로 뺀다.
- 03 측정: 재현율 83%, 오인식 21%.
- 3B 모델은 프롬프트에 적힌 음식 이름을 따라 쓰는 경향이 있어서, 프롬프트에 음식 이름을 넣지 않는다.

**OCR이 도울 수 있는 경우**: 글자가 보이는 포장 식품. 우유 팩, 두부·햄·라면 포장, 소스병 라벨(고추장·간장 등).

**OCR이 돕지 못하는 경우**
- 채소·과일·고기처럼 글자가 없는 재료. 오인식의 상당수가 여기서 나온다.
- 글자는 읽어도 재료가 아닌 경우: 브랜드명, '저지방', 유통기한 같은 글자. 걸러 내는 규칙이 필요하다.

**로컬 후보** (외부 유료 API 금지, NFR-01)
- PaddleOCR(한국어 모델), EasyOCR, Tesseract(kor)
- 모두 CPU로 돌릴 수 있지만 RAM과 처리 시간이 늘어난다.

**대안**
- (a) 비전 모델에 "포장에 적힌 글자도 읽어라"는 지시를 추가한다. 추가 설치가 필요 없다.
- (b) 사진 촬영 안내(가까이, 밝게, 칸별로).
- (c) 대응표와 재료 사전 보강.
- (d) 사용자 확인 단계(SCR-03)가 이미 오인식을 바로잡는다.

**순서 제안**
1. 사용자가 실패한 사진과 실제 재료를 몇 장 모은다.
2. 원인을 나눈다: 글자 있는 포장 / 글자 없는 신선식품 / 대응표 누락.
3. 포장 비중이 크면 OCR이나 (a)를 03 방식(정답 표 + 재현율·오인식)으로 비교해 결정한다.
4. 새 결정 ID(D-08 등)로 기록한다.
