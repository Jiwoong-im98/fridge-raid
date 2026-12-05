# 테스트 사진 20장 모으기 (PRD 5.6)

재료 인식(AI-01) 재현율·정밀도를 재는 테스트 세트. 사진은 `photos/`에 넣는다 (git 제외). 출처는 `manifest.csv`에 적는다 (git 포함).

## 구성과 파일 이름
| 구분 | 장수 | 파일 이름 | 고르는 기준 |
|---|---|---|---|
| 냉장고 안 | 8 | `f01.jpg` ~ `f08.jpg` | 문을 연 냉장고 안, 칸에 재료가 여러 개 보이는 사진 |
| 재료 여러 개 | 8 | `m01.jpg` ~ `m08.jpg` | 조리대·식탁·장바구니에 재료 3개 이상이 함께 있는 사진 |
| 한국 재료 | 4 | `k01.jpg` ~ `k04.jpg` | 대파·두부·배추·무·김치·애호박·깻잎 등이 보이는 사진 |

## 검색 링크 (Wikimedia Commons)
- 냉장고 안: [inside refrigerator](https://commons.wikimedia.org/w/index.php?search=inside+refrigerator+food&title=Special:MediaSearch&type=image) · [open fridge](https://commons.wikimedia.org/w/index.php?search=open+fridge&title=Special:MediaSearch&type=image) · [refrigerator contents](https://commons.wikimedia.org/w/index.php?search=refrigerator+contents&title=Special:MediaSearch&type=image)
- 재료 여러 개: [cooking ingredients](https://commons.wikimedia.org/w/index.php?search=cooking+ingredients+vegetables&title=Special:MediaSearch&type=image) · [groceries on table](https://commons.wikimedia.org/w/index.php?search=groceries+on+table&title=Special:MediaSearch&type=image) · [vegetables kitchen counter](https://commons.wikimedia.org/w/index.php?search=vegetables+kitchen+counter&title=Special:MediaSearch&type=image)
- 한국 재료: [Korean ingredients](https://commons.wikimedia.org/w/index.php?search=Korean+ingredients&title=Special:MediaSearch&type=image) · [대파](https://commons.wikimedia.org/w/index.php?search=%EB%8C%80%ED%8C%8C&title=Special:MediaSearch&type=image) · [두부](https://commons.wikimedia.org/w/index.php?search=%EB%91%90%EB%B6%80&title=Special:MediaSearch&type=image) · [napa cabbage radish](https://commons.wikimedia.org/w/index.php?search=napa+cabbage+radish&title=Special:MediaSearch&type=image) · [Korean market vegetables](https://commons.wikimedia.org/w/index.php?search=Korean+market+vegetables&title=Special:MediaSearch&type=image)

## 고르는 기준
- 재료가 눈으로 구분된다 (너무 어둡거나 흐리면 제외)
- 포장 글자만 보이고 내용물이 안 보이는 사진은 피한다
- 워터마크·사람 얼굴이 큰 사진은 피한다
- 가로·세로 800px 이상
- 라이선스가 **CC0 · Public domain · CC BY · CC BY-SA** 중 하나 (파일 페이지 오른쪽 또는 아래 "Licensing"에 표시)

## 받는 방법
1. 사진을 눌러 파일 페이지로 들어간다
2. **Download** 버튼 → 크기는 1280px 근처나 Original
3. 위 표의 이름으로 바꿔 `photos/`에 저장
4. `manifest.csv`에 한 줄 추가: 파일 이름, 파일 페이지 주소, 라이선스, 작성자 (모르면 빈칸 — 나중에 채움)

## 다 넣으면
"사진 다 넣었어"라고 알려 주면 Claude가 사진을 보고 `ground_truth.csv`(사진별 정답 재료) 초안을 만든다. 사용자가 확인·수정한 뒤 측정을 시작한다.
