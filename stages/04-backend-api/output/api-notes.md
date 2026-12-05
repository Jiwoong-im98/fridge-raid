# 04-backend-api 구현 노트

작성 2026-12-05 · 코드 `app/backend/` · 테스트 `app/backend/tests/` (43개 통과)

## 1. 구현한 것
| ID | 경로 | 파일 |
|---|---|---|
| API-01 | `POST /api/analyze` | `app/api/analyze.py`, `services/image.py`, `services/recognizer.py`, `services/normalizer.py` |
| API-02 | `POST /api/recipes/recommend` | `app/api/recipes.py`, `services/generator.py`, `services/recommender.py` |
| API-03 | `GET /api/recipes/{id}` | `app/api/recipes.py` |
| API-04 | `GET /api/analyses/{id}` | `app/api/analyses.py` |
| API-05 | `GET /api/ingredients?q=` | `app/api/ingredients.py` |
| API-06 | `GET /api/health` | (02에서 구현) |

- Ollama 클라이언트(`services/ollama_client.py`)
  - JSON 스키마를 `format`으로 넘기고, 응답은 Pydantic으로 다시 검증한다.
  - 호출은 잠금을 걸어 한 번에 하나만 보낸다(TD-06). 잠금 대기 시간도 시간 예산에 포함된다.
  - 전송 오류를 오류 코드로 바꾼다. 연결 실패는 ERR-04, 시간 초과는 ERR-06, GPU 메모리 부족은 ERR-07, 모델 미설치는 ERR-04(`ollama pull` 안내)다.
- 시간 예산(`services/budget.py`): API 요청 한 번에 `LLM_TIMEOUT_SEC`(60초)다. 재시도와 재요청은 남은 시간이 1초 이상일 때만 한다(#1).
- 오류 응답 형식은 `{"error": {"code", "message", "step"}}`이다. ERR-08을 뺀 오류는 모두 analyses에 `status=failed`, `error_code`, `failed_step`을 기록한다.
- 테이블은 서버가 시작할 때 `create_all`로 만든다. DB가 꺼져 있어도 서버는 뜨고, 상태는 API-06이 보여 준다.

## 2. 문서(TRD·PRD)와 달라진 점
| 항목 | TRD·PRD | 구현 | 이유 |
|---|---|---|---|
| API-01 응답 | ingredients만 있음 | `unregistered[]`, `prompt_version` 추가 | D-06: 대응표에 없는 이름은 재료 칩에 넣지 않고 따로 보여 준다 |
| API-02 응답 | `generated_count` | `shortfall`, `empty_reason`, `status`, `elapsed_ms` 추가. 추천 항목에 `servings` 추가 | #7·#3. `servings`는 화면 필터(FR-REC-06)에 필요하다 |
| API-03 | `owned` | `?analysis_id=`를 주면 계산하고, 없으면 `null` | 보유 여부는 분석(확정 재료) 기준이라서다 |
| analyses.status 값 | 업로드완료·인식중… | `uploaded`, `recognizing`, `awaiting_confirmation`, `recommending`, `completed`, `failed` | 코드 값은 영어로 둔다. 화면 문구는 05에서 한국어로 바꾼다 |
| recipe_ingredients | 컬럼 5개 | `position` 추가 | 재료 표시 순서 |
| 없는 id 조회 | 정의 없음 | 404 `NOT_FOUND` | ERR 목록에 새 ID를 만들지 않고 일반 코드로 둔다. 필요하면 ERR-09로 추가할지 결정 |
| 인식 옵션 | temperature 0, num_ctx 4096 | `num_predict` 1024 추가 | D-06: 같은 이름을 반복하는 루프를 끊는다 |
| ERR-05와 ERR-08 구분 | - | 응답이 두 번 모두 스키마 위반이면 ERR-05(502), 형식은 맞지만 쓸 만한 레시피가 0개면 ERR-08(200, 빈 목록) | 형식 실패는 다시 시도할 가치가 있고, 내용 실패는 재료를 고쳐야 한다 |
| 생성 레시피 검증 | 단계 수 비정상이면 1회 재시도 | 비정상 레시피는 버리고, 부족한 개수만큼 1회 재요청한다(최대 2회 호출) | 재시도와 재요청(#7)을 하나로 합쳤다 |

새 설정(`app/config.py`, 기본값이 있어 `.env`에 없어도 된다): `RECOGNIZE_PROMPT=recognize_v3`, `GENERATE_PROMPT=generate_v1`, `OLLAMA_NUM_CTX=4096`, `RECOGNIZE_NUM_PREDICT=1024`, `UPLOAD_DIR=uploads`

## 3. 검증
| 항목 | 결과 | 방법 |
|---|---|---|
| 재시도·타임아웃·연결 실패(ERR-04~06) | 통과 | pytest. 가짜 Ollama(`FakeLlm`), httpx `MockTransport`, SQLite |
| 사진 → 재료 → 레시피 | 통과 | 로컬 스택(Docker DB·백엔드 + Ollama)에 사진 2장. 화면 대신 HTTP 스크립트로 확인했다. `/docs`에서도 같은 순서로 해 볼 수 있다 |
| AC-02 형식·용량 | 통과 | pytest + 실제 서버. 텍스트 파일 → 415 ERR-02, 11MB → 413 ERR-01 |
| AC-05 확정 재료 0개 | 서버 쪽 통과 | API-02가 400 ERR-03을 준다. 버튼 비활성은 화면 일이라 05에서 확인한다 |
| AC-10 Ollama 꺼짐 | 통과 | 실제로 Ollama를 끄고 요청 → 503 ERR-04 안내. 서버는 계속 응답하고, health에서 `ollama: down`. 다시 켜자 정상 |

### 실제 스택 실행 기록
| 사진 | 인식 | 재료 | 추천 | 결과 |
|---|---|---|---|---|
| k01 (대파·당근·고춧가루…) | 2.4초 (비전 모델이 이미 올라가 있음) | 8개 모두 맞음 | **50.1초** (모델 교체 + 생성, 재부팅 뒤 첫 로드) | 3개, 일치율 100% |
| f08 (냉장고 채소 칸) | 13.5초 (텍스트 → 비전 교체 포함) | 7개 (셀러리·고추는 오인식) | 34.5초 | 3개, 일치율 100% |

## 4. 남은 문제
1. **재부팅 뒤 첫 추천이 60초 예산에 가깝다** (50.1초). 디스크에서 텍스트 모델을 처음 읽기 때문이다. 대응 후보:
   - (a) 서버 시작 때나 재료 확인 화면에서 미리 불러오기(warm-up)
   - (b) 예산을 늘리기
   - (c) 그대로 두고 ERR-06이 나면 다시 시도하도록 안내하기

   07 성능 점검 때 정한다.
2. **G-1(p90 30초)은 생성 경로에서 맞지 않는다.** 인식과 생성을 합치면 약 48초(두 번째 실행)다. DB 매칭(06)이 붙으면 대부분의 요청은 생성을 건너뛴다.
3. **재료 이름 비교가 단순하다.** 재료 사전이 비어 있어 "공백 무시 + 포함 관계"로 같은 재료를 판단한다(예: "돼지고기 목살"은 "돼지고기"와 같다고 본다). 06에서 사전의 aliases와 `is_basic_seasoning`으로 바꾼다. 기본 양념 목록도 지금은 코드 상수(`services/prompts.py`)에 있다.
4. **API-05는 사전이 비어 있어 결과가 없다.** 06의 seed로 채운다. 지금은 파이썬에서 거르고 있어서, 06에서 aliases GIN 인덱스 쿼리로 바꾼다.
5. **DB 세션은 동기 방식이다.** async 엔드포인트 안에서 짧은 동기 쿼리를 실행한다. 사용자가 1명인 로컬 앱이라 문제는 없지만, 동시 사용자가 늘면 재검토한다.
6. **마이그레이션 도구가 없다.** 스키마를 바꾸면 `create_all`은 기존 테이블을 고치지 않는다. 06에서 테이블을 바꿀 때 Alembic 도입이나 볼륨 초기화를 정한다.
7. **사진 보관 기간(D-05)은 아직 구현하지 않았다.** 업로드 사진은 `uploads/`(컨테이너 `/app/uploads` → `app/data/uploads`)에 쌓인다.
