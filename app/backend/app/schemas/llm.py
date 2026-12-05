"""LLM 출력 스키마 (TRD 7.2, 7.3). Ollama `format` 에 JSON 스키마로 넘기고, 응답은 다시 Pydantic 으로 검증한다."""

from typing import Literal

from pydantic import BaseModel, Field


class GeneratedIngredient(BaseModel):
    name: str
    amount: str


class GeneratedRecipe(BaseModel):
    title: str
    ingredients: list[GeneratedIngredient]
    steps: list[str]
    cook_time_min: int
    difficulty: Literal["쉬움", "보통", "어려움"]
    servings: int


class GeneratedRecipes(BaseModel):
    """AI-03 레시피 생성 출력."""

    recipes: list[GeneratedRecipe] = Field(min_length=1, max_length=3)


class DetectedIngredient(BaseModel):
    name: str
    quantity: str | None = None
    confidence: float = Field(ge=0, le=1)


class DetectedIngredients(BaseModel):
    """AI-01 재료 인식 출력."""

    ingredients: list[DetectedIngredient] = Field(max_length=30)
