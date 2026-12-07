"""업로드 사진 보관 기간 (POL-IMG-02, D-05: 30일 뒤 자동 삭제).

사진 파일의 수정 시각으로 기간을 잰다. 지운 사진은 analyses.image_path 를 비워
분석 기록(재료·추천)은 남기고 사진만 없앤다. 서버 시작 때 한 번, 그 뒤 하루에 한 번 돈다.
"""

import asyncio
import logging
import time
from pathlib import Path

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Analysis

log = logging.getLogger(__name__)
DAY_SEC = 24 * 60 * 60


def purge_old_photos(db: Session, upload_dir: str, days: int, now: float | None = None) -> int:
    """보관 기간이 지난 사진을 지우고 지운 개수를 돌려준다. days 가 0 이하면 아무것도 하지 않는다."""
    if days <= 0:
        return 0
    folder = Path(upload_dir)
    if not folder.is_dir():
        return 0
    cutoff = (now if now is not None else time.time()) - days * DAY_SEC
    removed = 0
    for f in folder.iterdir():
        if not f.is_file() or f.stat().st_mtime >= cutoff:
            continue
        try:
            f.unlink()
        except OSError as e:
            log.warning("사진 삭제 실패 %s: %s", f, e)
            continue
        removed += 1
        # 저장할 때와 같은 문자열(str(Path))로 기록돼 있다. 경로 표기가 달라도 파일 이름으로 찾는다
        db.execute(update(Analysis).where(Analysis.image_path.like(f"%{f.name}")).values(image_path=None))
    db.commit()
    if removed:
        log.info("보관 기간(%d일)이 지난 사진 %d장 삭제 (D-05)", days, removed)
    return removed


async def retention_loop(session_factory, upload_dir: str, days: int) -> None:
    """서버가 떠 있는 동안 하루에 한 번 정리한다. 실패해도 서버는 멈추지 않는다."""
    while True:
        try:
            def run() -> int:
                with session_factory() as db:
                    return purge_old_photos(db, upload_dir, days)
            await asyncio.to_thread(run)
        except Exception:  # noqa: BLE001 — DB 가 잠시 꺼져 있어도 다음 날 다시 한다
            log.exception("사진 보관 기간 정리 실패")
        await asyncio.sleep(DAY_SEC)
