"""요청·응답 스키마 (TRD 5장)."""

import uuid
from typing import Literal

from pydantic import BaseModel, Field

Difficulty = Literal["쉬움", "보통", "어려움"]


# API-01
class IngredientOut(BaseModel):
    name: str
    ingredient_id: int | None
    quantity: str
    confidence: float
    low_confidence: bool


class AnalyzeResponse(BaseModel):
    analysis_id: uuid.UUID
    status: str
    ingredients: list[IngredientOut]
    unregistered: list[str] = Field(
        description="모델이 답했지만 재료 대응표에 없는 이름. 재료 칩에 자동으로 넣지 않는다 (D-06)"
    )
    model_version: str
    prompt_version: str
    elapsed_ms: int


# API-02
class Filters(BaseModel):
    max_time: int | None = Field(default=None, ge=1, le=600, description="조리 시간 상한(분)")
    difficulty: Difficulty | None = None
    servings: int | None = Field(default=None, ge=1, le=20)


class RecommendRequest(BaseModel):
    analysis_id: uuid.UUID
    # 0개 검사는 ERR-03 으로 따로 한다 (TRD 5.1). 이름 1~30자, 최대 30개
    ingredients: list[str] = Field(default_factory=list, max_length=30)
    basic_seasoning_on: bool = True
    filters: Filters = Field(default_factory=Filters)
    generate: bool = Field(True, description="false 면 DB 매칭만 하고 AI 생성은 미룬다 (08: 저장된 레시피 먼저 보여 주기)")


class RecommendationOut(BaseModel):
    recipe_id: int
    title: str
    match_rate: float
    cook_time_min: int
    difficulty: str
    servings: int  # FR-REC-06 화면 필터용 (TRD 5 에 추가)
    missing: list[str]
    source: Literal["seed", "ai"]
    rank: int
    image_url: str | None = None  # D-09
    category: str | None = None


class RecommendResponse(BaseModel):
    analysis_id: uuid.UUID
    status: str
    recommendations: list[RecommendationOut]
    generated_count: int
    db_count: int = Field(0, description="DB(seed·검수된 AI) 매칭 결과 수 (POL-GEN-01)")
    shortfall: int = Field(0, description="목표 3개보다 부족한 수 (decisions #7)")
    generation_error: str | None = Field(None, description="DB 결과가 있어 그대로 돌려줬지만 AI 생성은 실패한 경우의 오류 코드")
    empty_reason: Literal["no_match"] | None = Field(None, description="ERR-08: 추천 0건 (decisions #3)")
    generation_pending: bool = Field(False, description="generate=false 로 AI 생성을 미뤘고 부족분이 있다. generate=true 로 다시 부르면 채운다 (08)")
    elapsed_ms: int


# API-03
class RecipeIngredientOut(BaseModel):
    name: str
    amount: str
    is_optional: bool
    is_basic_seasoning: bool = Field(description="기본 양념 여부. 화면은 토글이 켜져 있으면 '기본 양념'으로 표시한다")
    owned: bool | None = Field(None, description="analysis_id 를 주면 확정 재료 기준으로 계산")


class RecipeDetail(BaseModel):
    id: int
    title: str
    servings: int
    cook_time_min: int
    difficulty: str
    ingredients: list[RecipeIngredientOut]
    steps: list[str]
    source: str
    reviewed: bool
    model_version: str | None
    category: str | None = None
    cook_method: str | None = None
    image_url: str | None = None  # D-09: 식품안전나라 사진 주소. 브라우저가 불러온다
    step_images: list[str] = []  # steps 와 같은 순서, 사진 없는 단계는 ""
    description: str | None = None


# API-08 레시피 둘러보기 (SCR-08)
class RecipeCard(BaseModel):
    id: int
    title: str
    category: str | None
    cook_method: str | None
    image_url: str | None
    cook_time_min: int
    difficulty: str
    source: str


class CategoryCount(BaseModel):
    name: str
    count: int


class RecipeList(BaseModel):
    total: int
    categories: list[CategoryCount]
    items: list[RecipeCard]


# API-04
class AnalysisDetail(BaseModel):
    id: uuid.UUID
    status: str
    detected: dict | None
    confirmed: dict | None
    recommendations: list[RecommendationOut]
    timings: dict
    error: dict | None


# API-05
class IngredientSuggestion(BaseModel):
    id: int
    name: str
    category: str | None
