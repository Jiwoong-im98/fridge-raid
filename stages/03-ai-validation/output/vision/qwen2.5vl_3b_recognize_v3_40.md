# AI-01 재료 인식 측정 — `qwen2.5vl:3b`

프롬프트 `recognize_v3`, options {'temperature': 0, 'num_ctx': 4096}, 사진 40장 (`references/photos`, 출처·라이선스는 `references/manifest.csv`).

| 항목 | 값 | 기준 |
|---|---|---|
| 스키마 통과 | 40/40 | G-4 95% |
| 재현율 (전체 합산) | 105/126 = 83% | G-2 70% 이상 |
| 오인식 비율 (전체 합산) | 50/181 = 28% | PRD 5.6 20% 이하 |
| 첫 요청 (모델 로드 포함) | 14.88초 (로드 10.29초) | |
| 이후 요청 p50 / p90 | 2.5 / 4.8초 | TRD 4.2 예산 8~12초 |
| GPU 적재 | 1.0 (2.69/2.69GB), nvidia-smi 4409MiB | 6GB |

## 장면별 재현율
| 장면 | 사진 | 재현율 |
|---|---|---|
| 냉장고 | 9 | 20/25 = 80% |
| 요리 | 8 | 26/30 = 87% |
| 재료 | 23 | 59/71 = 83% |

## 세트별
| 세트 | 사진 | 재현율 | 오인식 |
|---|---|---|---|
| open-images | 20 | 55/66 = 83% | 17/77 = 22% |
| openverse | 20 | 50/60 = 83% | 33/104 = 32% |

## 사진별
| 사진 | 시간(초) | 재현율 | 놓친 재료 | 오인식 | 대응표에 없는 영어 이름 |
|---|---|---|---|---|---|
| f01.jpg | 14.88 | 50% | 오이 | 셀러리, 양파 |  |
| m01.jpg | 2.58 | 80% | 배추 | 양상추 |  |
| m02.jpg | 1.91 | 67% | 가지 |  |  |
| m03.jpg | 3.3 | 100% |  | 소금, 식초 |  |
| m04.jpg | 2.17 | 100% |  |  |  |
| m05.jpg | 2.37 | 75% | 대파 | 그린빈 |  |
| m06.jpg | 2.13 | 100% |  |  |  |
| m07.jpg | 2.34 | 100% |  |  |  |
| m08.jpg | 2.61 | 100% |  |  |  |
| m09.jpg | 2.6 | 60% | 양상추, 호박 | 망고 |  |
| m10.jpg | 2.49 | 33% | 감자, 양배추 | coconut, 사과, 호박 | coconut |
| m11.jpg | 2.42 | 100% |  | 멜론, 오이 |  |
| m12.jpg | 2.91 | 83% | 바질 | 양상추 |  |
| m13.jpg | 2.35 | 100% |  |  |  |
| m14.jpg | 1.67 | 0% | 파프리카 | 고추 |  |
| m15.jpg | 2.46 | 100% |  |  |  |
| m16.jpg | 3.14 | 80% | 대파 | 그린빈, 당근, 면 |  |
| m17.jpg | 2.13 | 100% |  |  |  |
| m18.jpg | 1.92 | 100% |  |  |  |
| m19.jpg | 1.92 | 100% |  |  |  |
| f02.jpg | 4.75 | 100% |  | cereal, 고추, 물, 치즈 | cereal |
| f03.jpg | 9.11 | 100% |  | canned, homestyle, tropicana | tropicana, homestyle, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned, canned |
| f04.jpg | 9.57 | 100% |  | 7Up, OceanSprayLight, Peanuts, 버터 | Ocean Spray Light, 7 Up, Peanuts |
| f05.jpg | 9.18 | 50% | 우유, 치즈 | cannedfood, cereal, 고추, 버터, 토마토 | canned food, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal, cereal |
| f06.jpg | 9.68 | 33% | 계란, 요거트 | 오이, 옥수수, 콩 |  |
| f07.jpg | 4.05 | 100% |  | beer, homestylepom, jelly, mayo, 버터 | home style pom, jelly, mayo, beer |
| f08.jpg | 3.06 | 100% |  | 셀러리 |  |
| f09.jpg | 3.23 | 100% |  | 고추, 사과, 양파 |  |
| k01.jpg | 3.7 | 100% |  | 식용유 |  |
| k02.jpg | 2.98 | 80% | 배추 | 양파 |  |
| k03.jpg | 2.92 | 100% |  |  |  |
| k04.jpg | 1.82 | 100% |  |  |  |
| k05.jpg | 1.79 | 100% |  |  |  |
| k06.jpg | 2.04 | 100% |  |  |  |
| k07.jpg | 2.57 | 100% |  |  |  |
| k08.jpg | 1.78 | 0% | 깻잎 | leaves | leaves |
| m20.jpg | 4.64 | 88% | 고추 | 양파 |  |
| m21.jpg | 2.49 | 100% |  |  |  |
| m22.jpg | 2.31 | 50% | 가지, 파프리카 |  |  |
| m23.jpg | 1.82 | 0% | 파프리카 | 고추 |  |
