"""
DB 연결 팩토리.

환경변수 DB_TYPE 에 따라 SQLite 또는 PostgreSQL 커넥션을 반환한다.
    sqlite      : sqlite3.Connection  (autocommit 없음 — 호출자가 commit/rollback)
    postgresql  : psycopg2.connection (autocommit=False 기본)

사용 예:
    from app.db.connection import get_connection
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(...)
        conn.commit()
    finally:
        conn.close()
"""

import sqlite3
from typing import Union

from app.core.config import settings


def get_connection() -> Union[sqlite3.Connection, "psycopg2.connection"]:
    if settings.DB_TYPE == "postgresql":
        import psycopg2
        return psycopg2.connect(
            host=settings.PG_HOST,
            port=settings.PG_PORT,
            user=settings.PG_USER,
            password=settings.PG_PASSWORD,
            dbname=settings.PG_DATABASE,
        )
    else:
        conn = sqlite3.connect(settings.SQLITE_DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn


def get_placeholder() -> str:
    """SQL 파라미터 플레이스홀더 반환 (%s for PG, ? for SQLite)."""
    return "%s" if settings.DB_TYPE == "postgresql" else "?"
