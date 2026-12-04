# 01-planning — 기획 문서 정리

## 목적
`references/`의 원본 문서(docx·pptx)를 Claude가 바로 읽을 수 있는 md로 옮기고, 문서 간 충돌·누락을 정리해 이후 단계의 기준 문서를 만든다.

## 입력
- `references/냉장고 레시피 통합 PRD v0.2.docx`
- `references/냉장고 레시피 TRD v0.1.docx`
- `references/냉장고 레시피 화면정의서 v0.1.pptx`
- `references/냉장고 레시피 기술 아키텍처.md`
- `references/FridgeRaid_문서모음/` (와이어프레임 이미지, 아키텍처 페이지)

## 할 일
1. 세 문서를 md로 변환 (표·ID 유지, 이미지는 경로로 연결)
2. 알려진 문제 정리 및 결정
   - 화면 타임아웃 60초 vs 서버 60초 × 재시도 1회 (최대 약 120초)
   - 필수 재료 0개 레시피의 일치율 0 나누기
   - ERR-08(200 빈 목록)과 "모든 오류는 status=오류" 충돌
   - 동시 로드 VRAM 7.9GB / 8.4GB 표기
   - 저장소 이름 `fridge-recipe` vs `FridgeRaid`
   - PRD 9.3 "와이어프레임 추가"는 화면정의서로 완료
3. 화면정의서의 가정 8개를 PRD에 반영할지 사용자와 확인

## 출력 (`output/`)
- `PRD.md`, `TRD.md`, `SCREENS.md` — 이후 단계의 기준 문서
- `decisions.md` — 위 문제별 결정 내용과 이유

## 검증
- [x] 원본의 모든 ID가 md에 빠짐없이 있다
- [x] 알려진 문제 6개가 모두 결정 또는 미정(D-xx)으로 기록됐다
- [x] 사용자가 `decisions.md`를 확인했다
