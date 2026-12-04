# 05-frontend — 화면

## 목적
SCR-01~05로 사진 업로드부터 레시피 상세까지 전체 흐름을 화면에서 쓸 수 있게 한다.

## 입력
- `stages/01-planning/output/SCREENS.md`
- `stages/04-backend-api/output/api-notes.md`
- `references/FridgeRaid_문서모음/wireframes/` — SCR-01~07 와이어프레임, flow.png
- `references/냉장고 레시피 앱 프로토타입 – 3D 폰 목업 · 화면 바로가기.html` — 시각 참고

## 할 일
1. 공통: 모바일 우선, 최대 768px, 하단 고정 주요 버튼, 포인트 색 orange-500
2. SCR-01 업로드·미리보기·오류
3. SCR-02 진행 오버레이: 4단계 표시, 경과 시간, 취소(AbortController), 오류·다시 시도
4. SCR-03 재료 칩·확인 필요 표시·수정 시트·자동완성(300ms)·기본 양념 토글
5. SCR-04 추천 카드·출처 배지·빈 상태·재료 다시 고르기
6. SCR-05 레시피 상세·보유/부족 라벨·알레르기 문구
7. 새로고침 시 API-04로 복구

## 출력
- `app/frontend/` 코드
- `output/screenshots/` — 화면별 캡처

## 검증
- [ ] AC-01, 03, 04, 05, 09, 11 화면에서 확인
- [ ] 모바일 브라우저 실기기 확인 (NFR-06)
- [ ] 색만으로 상태를 구분하는 곳이 없다
