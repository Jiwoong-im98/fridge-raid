# 06-db-matching — DB와 일치율 매칭

## 목적
seed 레시피 DB를 만들고, API-02가 DB 일치율 매칭을 먼저 하고 3개 미만일 때만 LLM으로 보충하게 한다.

## 입력
- `stages/01-planning/output/PRD.md` — POL-MATCH, POL-GEN
- `stages/01-planning/output/TRD.md` — 6장(데이터 모델·매칭 알고리즘)
- `stages/01-planning/output/decisions.md` — 일치율 0 나누기 처리
- `references/` (이 단계 폴더) — seed 레시피 원자료와 출처·라이선스

## 할 일
1. 테이블: ingredients, recipes, recipe_ingredients, analyses, recommendations (+ 마이그레이션)
2. seed: `db/seed/ingredients.csv`(동의어 포함), `recipes.json`(한식 50개, D-02), 비어 있으면 자동 적재
3. 정규화(AI-02): 이름·aliases·영한 대응표
4. matcher: 일치율, 부족 재료, 정렬(일치율 → 부족 수 → 시간), 최소 일치율(D-03), 최대 10개
5. API-02에 연결: DB 결과 n < 3이면 3 − n개만 생성 (POL-GEN-01)
6. D-04(AI 생성 레시피 재사용) 결정

## 출력
- `app/backend/`, `app/db/seed/`
- `output/matching-notes.md` — D-02·D-03·D-04 결정과 seed 출처

## 검증
- [ ] pytest: 일치율·정렬(AC-08), 기본 양념 토글, 동의어
- [ ] AC-06, AC-07 통과 (DB 3개 이상이면 LLM 미호출을 로그로 확인)
