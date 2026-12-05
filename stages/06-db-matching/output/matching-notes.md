# 06 결과 노트: DB와 일치율 매칭

작성 2026-12-05 · 기준: PRD v0.2.2(POL-MATCH, POL-GEN), TRD v0.1.2(6장), decisions.md(#2)

## 1. 결정 (확정 2026-12-05, 사용자 승인)

| ID | 내용 | 제안 | 근거 |
|---|---|---|---|
| D-02 | seed 레시피 출처와 개수 | **직접 작성한 한식 가정식 50개, 재료 사전 137개.** 공공 데이터는 라이선스를 확인한 뒤 추가 | PRD 권장안. 외부 문장을 옮기지 않아 라이선스 문제가 없다. 출처는 `references/README.md`와 seed 머리말에 기록 |
| D-03 | 표시 최소 일치율 | **50%** (`MIN_MATCH_RATE`로 조정) | PRD 권장안. 아래 3절 예시처럼 재료 2~7개일 때 DB 결과가 2~10개 나온다. 07에서 실제 사진으로 다시 본다 |
| D-04 | AI 생성 레시피 재사용 | **저장은 하되 `reviewed=true`만 다시 추천한다.** 검수는 DB에서 직접 `reviewed`를 바꾼다 | PRD 권장안. 검수하지 않은 레시피가 DB 결과처럼 보이는 것을 막는다 |

## 2. 만든 것

| 할 일 | 구현 |
|---|---|
| 1. 테이블과 마이그레이션 | 테이블 5개는 04에서 만든 그대로 둔다. `app/migrations.py`를 추가했다. 변경 기록을 버전 순서로 쌓고, 적용한 버전은 `schema_migrations`에 남겨 한 번만 실행한다. 0001: 동의어 GIN 인덱스(PostgreSQL). 0002: `recipe_ingredients.ingredient_id` 인덱스 |
| 2. seed | `app/db/seed/ingredients.csv`(동의어, 기본 양념 표시), `recipes.json`(50개). 백엔드 시작 시 테이블이 비어 있으면 넣는다(`services/seed.py`). 적재할 때 검사한다(단계 3~15, 재료 이름 중복, 사전에 없는 재료, 기본 양념이 아닌 필수 재료 1개 이상(#2), 난이도 값). Docker는 `./db/seed:/app/seed:ro`로 마운트한다 |
| 3. 정규화(AI-02) | `Dictionary`: 이름과 동의어를 재료 ID로 바꾸고, 대표 이름과 기본 양념 여부를 알려 준다. 사전에 없는 이름끼리는 `same_ingredient` 규칙으로 비교한다(아래) |
| 4. matcher | `services/matcher.py`. 일치율 = 보유 필수 ÷ 필수(선택 재료 제외, 토글이 켜져 있으면 기본 양념 제외). 필수가 0개면 제외. 50% 이상, 일치율 ↓ → 부족 수 ↑ → 시간 ↑, 최대 10개. 후보는 seed와 검수된 AI 레시피만 |
| 5. API-02 연결 | DB 매칭 → n < 3이면 3 − n개만 생성(POL-GEN-01). DB 결과 뒤에 생성 결과를 붙인다(TRD 6.2). DB 결과와 같은 제목의 생성 레시피는 버린다 |
| 6. D-04 | 1절 |

### 이름 비교 규칙 변경 (`same_ingredient`)

04에서는 한쪽이 다른 쪽에 포함되면 같은 재료로 봤다. 그래서 '오이'와 '오이피클'처럼 앞부분만 같은 다른 재료도 같다고 판단했다. 06에서는 사전 ID 비교를 먼저 하고, 사전에 없을 때만 아래 규칙으로 비교한다.
- 공백을 뺀 이름이 같다.
- 한쪽이 다른 쪽의 **뒷부분**이다. 예: 표고버섯 ↔ 버섯, 맛소금 ↔ 소금. 한국어 합성어는 뒤가 중심어이기 때문이다.
- 띄어 쓴 **낱말 하나**가 같다. 예: 돼지고기 목살 ↔ 돼지고기, 다진 마늘 ↔ 마늘.
- 앞부분만 같으면 다른 재료로 본다. 예: 오이 ↔ 오이피클, 고추 ↔ 고춧가루.
- 한 글자 이름은 완전히 같을 때만 같은 재료다.

### 계획과 달라진 점

| 항목 | 계획(TRD 6.2) | 실제 | 이유 |
|---|---|---|---|
| 후보 조회 | SQL로 보유 재료를 포함한 레시피만 | seed + 검수된 AI 레시피를 모두 읽어 Python에서 계산 | 레시피 50개라 충분히 빠르다. 사전에 없는 이름(이름 규칙 비교)도 놓치지 않는다. 수천 개가 되면 SQL로 좁힌다 |
| 마이그레이션 도구 | 언급 없음(+ 마이그레이션) | Alembic 대신 직접 만든 버전 러너 | 의존성 추가 없이 시작. 변경이 잦아지면 Alembic으로 옮긴다 |
| 생성 실패 시 | 오류 | **DB 결과가 있으면 그 결과로 200 응답**. `generation_error`에 코드, `shortfall`에 부족한 수를 담는다. DB 결과가 0개면 전처럼 오류 | Ollama가 꺼져 있어도 저장된 레시피는 보여 줄 수 있다. 화면(SCR-04)에 안내 문구 추가 |
| API-02 응답 | — | `db_count`, `generation_error` 필드 추가(추가만) | AC-07 확인과 화면 안내용 |
| API-03 `is_basic_seasoning` | 기본 양념 목록과 이름 비교 | 사전의 `is_basic_seasoning` | 사전이 기준 |
| '마늘' | — | 기본 양념으로 분류(동의어: 다진 마늘) | `BASIC_SEASONINGS`의 '다진 마늘'과 맞춘다 |
| seed 레시피 `reviewed` | — | `true` | 직접 작성해 검수한 레시피 |

## 3. 검증

### pytest (62개 통과, 06에서 18개 추가)

| 기준 | 테스트 |
|---|---|
| 일치율, 선택 재료 제외 | `test_rate_ignores_optional_and_seasoning_when_toggle_on` |
| 기본 양념 토글 | `test_toggle_off_counts_seasoning_as_missing`: 끄면 물·소금이 부족 재료가 되고 일치율 50% |
| 동의어 | `test_synonyms_match`(달걀·파 → 계란·대파), `test_specific_name_matches_generic_recipe_ingredient`(표고버섯 → 버섯), `test_aliases_loaded` |
| 정렬(AC-08)·최대 10개·표시 기준 | `test_sorted_rate_missing_time_and_limited`, `test_min_rate_filters` |
| AC-07 | `test_db_three_or_more_skips_llm`: LLM 호출 0회, 로그 "LLM 생성 생략", 10개 모두 seed |
| AC-06 | `test_db_two_generates_only_one`: DB 2개 → 1개만 생성해 3개, 생성 결과는 맨 끝 |
| 생성 실패 시 DB 결과 | `test_generation_failure_still_returns_db_results` |
| DB와 같은 제목의 생성 레시피 버림 | `test_generated_title_same_as_db_is_dropped` |
| D-04 | `test_unreviewed_ai_recipe_not_reused`: 검수 전에는 제외, 검수 후에는 후보 |
| seed 품질 | `test_seed_loads_all`(50개 모두 통과, 두 번 넣어도 0개), `test_every_seed_recipe_has_non_seasoning_required`(#2), `test_basic_seasonings_are_flagged`, `test_recognizer_names_are_in_dictionary`(영한 대응표의 한국어 이름 120개가 모두 사전에 있음) |
| 이름 규칙 | `test_same_ingredient_suffix_and_token_rules` |

### 재료 조합별 DB 결과 (SQLite + 실제 seed)

| 확정 재료 (기본 양념 켬) | DB 결과 | 상위 결과 | LLM 생성 |
|---|---|---|---|
| 계란, 대파 | 10 | 계란국·계란말이·계란찜 100% | 안 함 |
| 계란, 대파, 양파, 두부, 김치, 밥 | 10 | 계란볶음밥·계란국·계란말이 100% | 안 함 |
| 미역, 소고기 | 2 | 소고기미역국 100%, 소고기장조림 50% | 1개 |
| 가지 | 1 | 가지볶음 50% | 2개 |
| 오징어 | 0 | (오징어볶음 33%, 기준 미만) | 3개 |

### seed 구성
- 난이도: 쉬움 38개, 보통 12개.
- 조리 시간: 10~70분, 중앙값 20분.
- 자주 쓰인 필수 재료: 대파 26, 양파 16, 계란 11, 김치·두부·감자 6. 기본 양념 제외.

### 실제 스택 확인 (Docker PostgreSQL 16, 2026-12-05)
- 백엔드 시작 로그: 마이그레이션 0001·0002 적용, `seed 적재: {'ingredients': 137, 'recipes': 50, 'skipped': 0} (/app/seed)`
- DB 조회:
  - recipes: seed 50개(`reviewed=t`), 04·05 테스트에서 생긴 AI 레시피 21개(`reviewed=f`, D-04에 따라 후보에서 제외)
  - ingredients: 137개, 기본 양념 10개
  - `schema_migrations` 2행. 인덱스 `ix_ingredients_aliases_gin`, `ix_recipe_ingredients_ingredient_id` 있음
  - 동의어: 계란 {달걀}, 대파 {파}, 돼지고기 {돼지, 삼겹살, 목살, …}
- API-05 자동완성: '감' → 감자, '달걀' → 계란(동의어 검색)
- AC-07: '달걀, 파'로 추천하면 DB 결과 10개, 생성 0개, 32ms. 로그에 `DB 결과 10개 → LLM 생성 생략 (POL-GEN-01)`. 05에서는 AI 생성으로 37~44초 걸렸다
- AC-06 실제 생성 호출(exaone)은 메모리 여유가 적어 pytest로만 확인했다(`test_db_two_generates_only_one`). 07 전체 측정 때 함께 본다

## 4. 남은 문제
1. seed 50개는 한식 가정식 위주다. 03 테스트 사진의 서양 재료(셀러리·딜·버터 등)만 있으면 DB 결과가 적어 AI 생성으로 넘어간다.
2. D-03 50%는 재료가 적으면 결과가 1~2개뿐이다. 07에서 실제 사진으로 확인한다.
3. 검수 화면이 없다. AI 레시피 검수는 DB에서 직접 한다(PRD 권한 표).
4. 필터(30분 이내·난이도)는 아직 매칭에 반영하지 않았다(P1, SCR-04 필터와 함께).
