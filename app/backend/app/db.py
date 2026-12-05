import logging
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

log = logging.getLogger(__name__)

engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """요청마다 세션 하나. 테스트에서는 SQLite 세션으로 바꿔 끼운다."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """테이블이 없으면 만들고, 변경 기록(migrations)을 적용하고, 비어 있으면 seed 를 넣는다 (TRD 6.1·6.3).
    DB 가 꺼져 있어도 서버는 뜬다 — 상태는 API-06 이 보여 준다."""
    from app import models  # noqa: F401 — 테이블 등록

    from app.migrations import migrate
    from app.services import seed

    try:
        Base.metadata.create_all(engine)
        migrate(engine)
    except Exception as e:  # noqa: BLE001
        log.warning("테이블 생성 실패 (DB 연결 확인 필요): %s", e)
        return
    directory = seed.seed_dir(get_settings().seed_dir)
    if directory is None:
        log.warning("seed 폴더를 찾지 못했어요 (SEED_DIR 확인). 추천은 AI 생성만 씁니다")
        return
    with SessionLocal() as db:
        added = seed.load(db, directory)
    log.info("seed 적재: %s (%s)", added, directory)
