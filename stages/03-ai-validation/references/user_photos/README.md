# 직접 찍은 사진 (OCR 실험·할 일 3번)

집 냉장고나 식재료를 휴대폰으로 찍은 사진으로 "비전만"과 "비전 + OCR"을 비교한다.
사진 파일은 커밋하지 않는다(.gitignore). 이 README와 `ground_truth.csv`만 커밋한다.

## 1. 사진 넣기
- 이 폴더에 `.jpg`(또는 `.png`·`.webp`)로 넣는다. 아이폰 HEIC는 읽지 못하므로 JPG로 바꾸거나 '호환성 우선'으로 찍는다.
- 파일 이름은 영문·숫자로: `u01.jpg`, `u02.jpg` …
- 권장 구성 (5~10장):
  - 한국어 라벨이 보이는 포장 식품(두부·우유·고추장·햄·김치 통 등)이 있는 칸 2~4장 ← OCR 효과를 보는 사진
  - 채소·계란처럼 글자 없는 재료가 있는 칸 2~3장
  - 냉장고 전체 1~2장
- 얼굴·주소·택배 송장 같은 개인정보가 찍히지 않게 한다.

## 2. 정답 적기 (`ground_truth.csv`)
사진마다 한 줄. 재료는 `;`로 구분하고, 재료 사전 이름(예: 계란, 대파, 두부, 우유, 고추장, 햄)으로 쓴다.

```
file,scene,ingredients,optional,note
u01.jpg,냉장고,두부;우유;계란,김치,문 칸 포함
u02.jpg,재료,양파;대파;감자,,도마 위
```
- `ingredients`: 사진에서 **보이는** 재료(반드시 찾아야 하는 것)
- `optional`: 찾아도 되고 못 찾아도 되는 것(일부만 보임, 양념병 등). 찾으면 오인식으로 세지 않는다
- `scene`: `냉장고` 또는 `재료`

## 3. 실행
```
cd app/backend
.venv/Scripts/python.exe -m scripts.eval_ocr --set user
```
- 비전 모델(Ollama qwen2.5vl:3b)을 실제로 호출한다. Ollama가 켜져 있어야 하고, 사진 한 장에 10~20초 걸린다.
- 결과: `stages/03-ai-validation/output/ocr/ocr_user.md`(요약). 원본 결과(`ocr_user.json`, `user_*.json`)는 커밋하지 않는다.
- 비전·OCR 결과는 저장해 두고 다시 쓴다. 사진을 추가하면 새 사진만 돌린다. 처음부터 다시: `--rerun`
