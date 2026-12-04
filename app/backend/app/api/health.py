"""API-06 GET /api/health — 서버·DB·Ollama 상태 (FR-COM-03, AC-10)."""

import logging
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import engine
from app.services import ollama_client

log = logging.getLogger(__name__)
router = APIRouter()

Status = Literal["ok", "down"]


class ModelStatus(BaseModel):
    vision: bool
    text: bool


class HealthResponse(BaseModel):
    server: Literal["ok"] = "ok"
    db: Status
    ollama: Status
    models: ModelStatus


def check_db() -> Status:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception as e:  # noqa: BLE001 — 상태 확인은 어떤 실패든 down 으로 본다
        log.warning("db health check failed: %s", e)
        return "down"


async def fetch_ollama_models(settings: Settings = Depends(get_settings)) -> list[str] | None:
    try:
        return await ollama_client.list_models(settings)
    except Exception as e:  # noqa: BLE001
        log.warning("ollama health check failed: %s", e)
        return None


@router.get("/health", response_model=HealthResponse)
async def health(
    settings: Settings = Depends(get_settings),
    db_status: Status = Depends(check_db),
    installed: list[str] | None = Depends(fetch_ollama_models),
) -> HealthResponse:
    models = installed or []
    return HealthResponse(
        db=db_status,
        ollama="ok" if installed is not None else "down",
        models=ModelStatus(
            vision=ollama_client.has_model(models, settings.vision_model),
            text=ollama_client.has_model(models, settings.text_model),
        ),
    )
