# IRAC 리포트 저장/조회 Repository
# irac_report_results 테이블 관리 — 새 리포트 구조 기준

import json
import logging
from typing import List, Optional

import psycopg2
import psycopg2.extras

from app.core.config import settings

logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS irac_report_results (
    result_id               SERIAL PRIMARY KEY,
    comparison_query        TEXT,
    issue                   JSONB,
    win_similarity_percent  FLOAT,
    loss_similarity_percent FLOAT,
    facts                   JSONB,
    rule                    JSONB,
    win_precedent           JSONB,
    loss_precedent          JSONB,
    application             JSONB,
    conclusion              JSONB,
    win_probability         FLOAT CHECK (win_probability >= 0.0 AND win_probability <= 1.0),
    created_at              TIMESTAMP DEFAULT NOW()
);
"""


def _get_conn():
    return psycopg2.connect(
        host=settings.PG_HOST,     port=settings.PG_PORT,
        user=settings.PG_USER,     password=settings.PG_PASSWORD,
        dbname=settings.PG_DATABASE,
    )


def init_table() -> None:
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(CREATE_TABLE_SQL)
    conn.commit()
    cur.close(); conn.close()
    logger.info("irac_report_results 테이블 준비 완료")


def save(data: dict) -> int:
    """리포트 저장 → result_id 반환."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO irac_report_results (
            comparison_query, issue,
            win_similarity_percent, loss_similarity_percent,
            facts, rule, win_precedent, loss_precedent,
            application, conclusion, win_probability
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        RETURNING result_id
        """,
        (
            data["comparison_query"],
            json.dumps(data["issue"],          ensure_ascii=False),
            data["win_similarity_percent"],
            data["loss_similarity_percent"],
            json.dumps(data["facts"],          ensure_ascii=False),
            json.dumps(data["rule"],           ensure_ascii=False),
            json.dumps(data["win_precedent"],  ensure_ascii=False),
            json.dumps(data["loss_precedent"], ensure_ascii=False),
            json.dumps(data["application"],    ensure_ascii=False),
            json.dumps(data["conclusion"],     ensure_ascii=False),
            data["win_probability"],
        ),
    )
    result_id = cur.fetchone()[0]
    conn.commit()
    cur.close(); conn.close()
    logger.info("리포트 저장 완료 — result_id: %d", result_id)
    return result_id


def get_by_id(result_id: int) -> Optional[dict]:
    conn = _get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM irac_report_results WHERE result_id = %s", (result_id,))
    row = cur.fetchone()
    cur.close(); conn.close()
    return dict(row) if row else None


def get_list(limit: int = 20, offset: int = 0) -> List[dict]:
    conn = _get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT result_id, comparison_query, win_probability, created_at
        FROM irac_report_results
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
        """,
        (limit, offset),
    )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [dict(r) for r in rows]


def delete(result_id: int) -> None:
    """result_id로 리포트 삭제."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM irac_report_results WHERE result_id = %s", (result_id,))
    conn.commit()
    cur.close(); conn.close()
    logger.info("리포트 삭제 완료 — result_id: %d", result_id)
