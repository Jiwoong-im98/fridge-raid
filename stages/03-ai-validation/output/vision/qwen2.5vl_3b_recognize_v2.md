# AI-01 재료 인식 측정 — `qwen2.5vl:3b`

프롬프트 `recognize_v2`, options {'temperature': 0, 'num_ctx': 4096}, 사진 20장 (`references/photos`, Open Images CC BY 2.0).

| 항목 | 값 | 기준 |
|---|---|---|
| 스키마 통과 | 20/20 | G-4 95% |
| 재현율 (전체 합산) | 15/66 = 23% | G-2 70% 이상 |
| 오인식 비율 (전체 합산) | 43/62 = 69% | PRD 5.6 20% 이하 |
| 첫 요청 (모델 로드 포함) | 11.13초 (로드 8.47초) | |
| 이후 요청 p50 / p90 | 8.2 / 9.3초 | TRD 4.2 예산 8~12초 |
| GPU 적재 | 1.0 (2.76/2.76GB), nvidia-smi 4038MiB | 6GB |

## 장면별 재현율
| 장면 | 사진 | 재현율 |
|---|---|---|
| 냉장고 | 1 | 0/2 = 0% |
| 요리 | 7 | 6/28 = 21% |
| 재료 | 12 | 9/36 = 25% |

## 사진별
| 사진 | 시간(초) | 재현율 | 놓친 재료 | 오인식 | 영어 이름 |
|---|---|---|---|---|---|
| f01.jpg | 11.13 | 0% | 당근, 오이 | carrots, cucumber, dill, onions | carrots, cucumber, dill, onions |
| m01.jpg | 2.51 | 0% | 당근, 배추, 브로콜리, 아스파라거스, 파프리카 | asparagus, bellpepper, broccoli, carrot, lettuce | broccoli, carrot, asparagus, lettuce, bell pepper |
| m02.jpg | 8.14 | 33% | 가지, 애호박 | 호박 |  |
| m03.jpg | 5.46 | 67% | 오이 | 마늘, 마늘가루, 물엿, 소금, 크림 |  |
| m04.jpg | 8.22 | 0% | 당근, 셀러리, 애호박 | 호박 |  |
| m05.jpg | 8.21 | 25% | 대파, 오이, 파프리카 |  |  |
| m06.jpg | 8.55 | 50% | 오이 | 구이자리, 호박 |  |
| m07.jpg | 10.78 | 0% | 무, 애호박 | 토마토 |  |
| m08.jpg | 8.38 | 0% | 가지, 그린빈, 무, 브로콜리, 오이 | 고추, 버섯 |  |
| m09.jpg | 2.67 | 0% | 브로콜리, 양상추, 오이, 토마토, 호박 | broccoli, cucumber, mango, peas, tomato | broccoli, tomato, cucumber, mango, peas |
| m10.jpg | 8.48 | 33% | 감자, 배추 | 사과, 호박 |  |
| m11.jpg | 8.3 | 50% | 애호박 |  |  |
| m12.jpg | 9.62 | 17% | 바질, 양파, 오이, 올리브, 치즈 | 크림치즈 |  |
| m13.jpg | 3.01 | 50% | 빵, 새우 | 밀크, 버거빵, 버터, 크랩스프리트 |  |
| m14.jpg | 1.73 | 0% | 파프리카 | 오렌지페퍼 |  |
| m15.jpg | 2.43 | 0% | 딸기, 양상추, 양파, 오이 | cucumber, lettuce, onions, strawberries | strawberries, cucumber, lettuce, onions |
| m16.jpg | 9.29 | 20% | 대파, 돼지고기, 양상추, 오이 | 감자, 버섯 |  |
| m17.jpg | 2.17 | 67% | 굴 | 오징어 |  |
| m18.jpg | 9.13 | 0% | 가재, 라임 | 돼지고기, 물 |  |
| m19.jpg | 2.09 | 100% |  |  |  |
