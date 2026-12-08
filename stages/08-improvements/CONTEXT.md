# 08-improvements — 공개 후 개선

## 목적
07 회고의 "다음 개선"과 사용자가 정한 할 일을 하나씩 반영한다. 공개된 MVP의 동작은 깨지 않는다.

## 입력
- `stages/07-release/output/retrospective.md` — 5장 다음 개선
- `stages/07-release/output/acceptance.md` — 생성 레시피 검토 결과
- `stages/01-planning/output/` 의 PRD·TRD·SCREENS (ID는 추가만)

## 할 일 (우선순위 순)
1. SCR-04 결과 카드에서 레시피 이름을 누르면 조리 방법을 그 자리에서 펼치기 (사용자 요청 2026-12-06)
2. 생성 프롬프트: 어울리지 않는 재료는 빼도 되게, 단계에 나온 재료와 재료 목록 대조
3. 실제 냉장고 사진 확인 (사용자 사진, NFR-06) — 07에서 이월
4. 한국어 포장 사진으로 OCR 재실험
5. 생성 시간 단축 검토 (작은 한국어 모델, SSE)

## 출력 (`output/`)
- `improvements.md` — 항목별 변경, 검증 결과

## 검증
- [ ] pytest 전부 통과, `tsc`·`eslint` 오류 없음
- [ ] 바뀐 화면은 운영 모드 모바일 E2E로 확인
- [ ] 사용자 승인
