# 유저 저장/조회 Repository
# TB_USER 테이블 직접 관리

import logging
from typing import Optional

import psycopg2
import psycopg2.extras

from app.core.config import settings

logger = logging.getLogger(__name__)

# DDL — 서버 최초 실행 시 자동 생성 (TB_USER ERD 기준)
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS tb_user (
    user_id       BIGSERIAL PRIMARY KEY,
    google_uid    VARCHAR(100) UNIQUE NOT NULL,
    email         VARCHAR(200) UNIQUE NOT NULL,
    name          VARCHAR(100),
    role          VARCHAR(20) DEFAULT 'user',
    created_at    TIMESTAMP DEFAULT NOW(),
    last_login_at TIMESTAMP DEFAULT NOW(),
    refresh_token TEXT,
    token_expires TIMESTAMP
);
"""


def _get_conn():
    return psycopg2.connect(
        host=settings.PG_HOST,
        port=settings.PG_PORT,
        user=settings.PG_USER,
        password=settings.PG_PASSWORD,
        dbname=settings.PG_DATABASE,
    )


def init_table() -> None:
    """tb_user 테이블 생성 (없으면 생성, 있으면 무시)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(CREATE_TABLE_SQL)
    conn.commit()
    cur.close()
    conn.close()
    logger.info("tb_user 테이블 준비 완료")


def get_by_google_uid(google_uid: str) -> Optional[dict]:
    """google_uid로 유저 조회."""
    conn = _get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "SELECT * FROM tb_user WHERE google_uid = %s",
        (google_uid,)
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    return dict(row) if row else None


def create_or_update(google_uid: str, email: str, name: str) -> dict:
    """유저 생성 또는 로그인 시간 갱신 — upsert 방식.

    최초 로그인 시 생성, 재로그인 시 last_login_at 갱신.
    """
    conn = _get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        INSERT INTO tb_user (google_uid, email, name, last_login_at)
        VALUES (%s, %s, %s, NOW())
        ON CONFLICT (google_uid) DO UPDATE SET
            last_login_at = NOW(),
            name          = EXCLUDED.name
        RETURNING *
        """,
        (google_uid, email, name),
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    logger.info("유저 저장/갱신 완료 — email: %s", email)
    return dict(row)
