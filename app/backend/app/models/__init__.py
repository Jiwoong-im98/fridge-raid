"""SQLAlchemy 모델 (TRD 6.1). PostgreSQL 전용 타입은 SQLite(테스트)에서 JSON 으로 대체된다."""

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

JsonB = JSON().with_variant(JSONB(), "postgresql")
StrArray = JSON().with_variant(ARRAY(String), "postgresql")


class AnalysisStatus:
    """analyses.status 값 (PRD 3.4 / TRD 4.3). 화면 문구는 프런트에서 한국어로 바꾼다."""

    UPLOADED = "uploaded"  # 업로드완료
    RECOGNIZING = "recognizing"  # 인식중
    AWAITING_CONFIRMATION = "awaiting_confirmation"  # 확인대기
    RECOMMENDING = "recommending"  # 추천중
    COMPLETED = "completed"  # 추천완료
    FAILED = "failed"  # 오류


class Ingredient(Base):
    """재료 사전. 06-db-matching 에서 seed 로 채운다."""

    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    aliases: Mapped[list[str]] = mapped_column(StrArray, default=list)
    category: Mapped[str | None] = mapped_column(String(30))
    is_basic_seasoning: Mapped[bool] = mapped_column(Boolean, default=False)


class Recipe(Base):
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    cook_time_min: Mapped[int] = mapped_column(Integer)
    difficulty: Mapped[str] = mapped_column(String(10))
    servings: Mapped[int] = mapped_column(Integer)
    steps: Mapped[list[str]] = mapped_column(JsonB)
    source: Mapped[str] = mapped_column(String(10))  # seed | ai
    model_version: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False)  # source=ai 는 false (D-04)
    # 08 SCR-08 둘러보기: 분류(반찬·밥·국&찌개·일품·기타), 조리법, 사진 주소(D-09, 식품안전나라 원본 주소)
    category: Mapped[str | None] = mapped_column(String(20))
    cook_method: Mapped[str | None] = mapped_column(String(20))
    image_url: Mapped[str | None] = mapped_column(String(300))
    step_images: Mapped[list[str] | None] = mapped_column(JsonB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="RecipeIngredient.position"
    )


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True)
    raw_name: Mapped[str] = mapped_column(String(50), primary_key=True)
    ingredient_id: Mapped[int | None] = mapped_column(ForeignKey("ingredients.id"))  # 미등록이면 NULL
    amount: Mapped[str] = mapped_column(String(50), default="")
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False)
    position: Mapped[int] = mapped_column(Integer, default=0)  # 화면 표시 순서 (TRD 6.1 에 추가)

    recipe: Mapped[Recipe] = relationship(back_populates="ingredients")


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    image_path: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(30), default=AnalysisStatus.UPLOADED)
    detected_json: Mapped[dict | None] = mapped_column(JsonB)
    confirmed_json: Mapped[dict | None] = mapped_column(JsonB)
    basic_seasoning_on: Mapped[bool] = mapped_column(Boolean, default=True)
    model_version: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    timings: Mapped[dict] = mapped_column(JsonB, default=dict)
    error_code: Mapped[str | None] = mapped_column(String(10))
    failed_step: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", order_by="Recommendation.rank"
    )


class Recommendation(Base):
    __tablename__ = "recommendations"

    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True)
    rank: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id"))
    match_rate: Mapped[float] = mapped_column(Numeric(4, 3))
    missing_ingredients: Mapped[list[str]] = mapped_column(JsonB, default=list)

    analysis: Mapped[Analysis] = relationship(back_populates="recommendations")
    recipe: Mapped[Recipe] = relationship()
