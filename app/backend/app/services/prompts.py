"""프롬프트 파일 읽기 (TRD 7.1). 파일 이름이 곧 버전이다: app/prompts/<version>.txt"""

from functools import lru_cache
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parents[1] / "prompts"

# 기본 양념 (FR-ING-04 "소금·간장·식용유 등"). 06 에서 재료 사전의 is_basic_seasoning 으로 바꾼다
BASIC_SEASONINGS = ["소금", "후추", "설탕", "간장", "식용유", "참기름", "식초", "물", "고춧가루", "다진 마늘"]


@lru_cache
def load(version: str) -> str:
    return (PROMPT_DIR / f"{version}.txt").read_text(encoding="utf-8")
