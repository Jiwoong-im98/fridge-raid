import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyses, analyze, health, ingredients, recipes
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.errors import AppError, app_error_handler
from app.services.retention import retention_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    settings = get_settings()
    # D-05: 보관 기간이 지난 사진 정리 (시작 때 한 번, 그 뒤 하루에 한 번)
    task = asyncio.create_task(retention_loop(SessionLocal, settings.upload_dir, settings.photo_retention_days))
    yield
    task.cancel()


app = FastAPI(title="냉장고 레시피 API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_origin_regex=get_settings().cors_origin_regex,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(AppError, app_error_handler)

app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(analyze.router, prefix="/api", tags=["analyze"])
app.include_router(recipes.router, prefix="/api", tags=["recipes"])
app.include_router(analyses.router, prefix="/api", tags=["analyses"])
app.include_router(ingredients.router, prefix="/api", tags=["ingredients"])
