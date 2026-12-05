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
    """테이블이 없으면 만든다 (TRD 6.1). 마이그레이션 도구는 스키마가 굳은 뒤(06 이후) 검토한다.
    DB 가 꺼져 있어도 서버는 뜬다 — 상태는 API-06 이 보여 준다."""
    from app import models  # noqa: F401 — 테이블 등록

    try:
        Base.metadata.create_all(engine)
    except Exception as e:  # noqa: BLE001
        log.warning("테이블 생성 실패 (DB 연결 확인 필요): %s", e)
