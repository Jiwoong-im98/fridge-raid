"""스키마 변경 기록 (06). 새 테이블은 create_all 이 만들고, 그 뒤의 변경(인덱스·컬럼 추가)은 여기에 순서대로 쌓는다.
적용한 버전은 schema_migrations 에 남겨 한 번만 실행한다.

Alembic 은 의존성 추가라 MVP 에서는 쓰지 않는다. 변경이 잦아지면 07 이후 Alembic 으로 옮긴다.
"""

import logging

from sqlalchemy import Engine, text

log = logging.getLogger(__name__)

# (버전, 설명, SQL, 적용할 DB 종류). DB 종류가 맞지 않으면 건너뛰고 적용한 것으로 기록한다
MIGRATIONS: list[tuple[str, str, str, tuple[str, ...]]] = [
    ("0001", "재료 동의어 GIN 인덱스 (TRD 6.1, POL-MATCH-02)",
     "CREATE INDEX IF NOT EXISTS ix_ingredients_aliases_gin ON ingredients USING GIN (aliases)", ("postgresql",)),
    ("0002", "레시피 재료의 재료 ID 인덱스 (TRD 6.2 후보 조회)",
     "CREATE INDEX IF NOT EXISTS ix_recipe_ingredients_ingredient_id ON recipe_ingredients (ingredient_id)",
     ("postgresql", "sqlite")),
    ("0003", "레시피 분류·조리법·사진 주소 (08, SCR-08, D-09)",
     "ALTER TABLE recipes ADD COLUMN IF NOT EXISTS category VARCHAR(20); "
     "ALTER TABLE recipes ADD COLUMN IF NOT EXISTS cook_method VARCHAR(20); "
     "ALTER TABLE recipes ADD COLUMN IF NOT EXISTS image_url VARCHAR(300); "
     "ALTER TABLE recipes ADD COLUMN IF NOT EXISTS step_images JSONB",
     ("postgresql",)),
]


def migrate(engine: Engine) -> list[str]:
    applied_now = []
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version VARCHAR(20) PRIMARY KEY, description VARCHAR(200))"
        ))
        done = {row[0] for row in conn.execute(text("SELECT version FROM schema_migrations"))}
        for version, desc, sql, dialects in MIGRATIONS:
            if version in done:
                continue
            if engine.dialect.name in dialects:
                conn.execute(text(sql))
            conn.execute(text("INSERT INTO schema_migrations (version, description) VALUES (:v, :d)"),
                         {"v": version, "d": desc})
            applied_now.append(version)
            log.info("마이그레이션 %s 적용: %s", version, desc)
    return applied_now
