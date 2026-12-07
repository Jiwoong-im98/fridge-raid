# OCR 보조 실험 결과 — 03 테스트 사진 40장 (자동 생성)

비전 기준선: `qwen2.5vl_3b_recognize_v3_40.json` + 대응표 후처리. OCR: RapidOCR PP-OCRv5 한국어 mobile, 신뢰도 ≥ 0.8.

| 방식 | 묶음 | 재현율 | 오인식 | DB 추천 중 정답 재료 추천과 겹침 |
|---|---|---|---|---|
| 비전만 (지금 앱) | 전체 | 105/126 = 83% | 35/166 = 21% | 97/129 (정답 재료 추천 117개) |
| 비전만 (지금 앱) | 냉장고 사진 | 20/25 = 80% | 17/52 = 33% |  |
| 비전 + OCR | 전체 | 105/126 = 83% | 35/166 = 21% | 97/129 (정답 재료 추천 117개) |
| 비전 + OCR | 냉장고 사진 | 20/25 = 80% | 17/52 = 33% |  |

OCR 처리 시간: 중앙값 0.39초, 최대 1.82초 (CPU, 첫 장은 모델 로드 포함)
글자를 하나라도 읽은 사진 8/40, 재료로 바뀐 사진 2/40, 기준선에 새 재료를 더한 사진 0/40

## OCR이 재료를 더한 사진

| 사진 | 더한 재료 (근거 글자) | 맞음 | 오인식 |
|---|---|---|---|

## OCR이 읽은 글자 (신뢰도 ≥ 0.8, 사진별)

- f01.jpg: Jual Cool / CATCHER
- m03.jpg: Cucumber Salad / Ingredients: / 2 small cucumbers, thinly sliced / 1/2 small red onion, thinly sliced / 1 large tomato, halved and sliced / 3 tablespoons mayonnaise / 1 tablespoon white vinegar / 1 tablespoon sugar / 1/4 teaspoon salt / 1/2 teaspoon ground black pepper / Directions: / In a medium bowl, toss together the cucumbers, red onion and / tomato. / Gently stir in the mayonnaise, vinegar, sugar, salt and pepper until / coated. / Cover and refrigerate for at least one hour before serving. Serves 4.
- m05.jpg: 025
- f02.jpg: AHANDY PAC / 18AUG H
- f03.jpg: decel / 5o% less calories / Light / Tropicana / HLIM / 10 / HOMESTYLE
- f04.jpg: Silk / SOYMILK / Silk / zerg / SOYMILK / N / OceanSpray
- f06.jpg: Stonyfied / Low Fa / CHOBAN / CHOBAN
- f07.jpg: Sunl / pple juice / CAISPER / CAISPEA / soymil / Vanilla
