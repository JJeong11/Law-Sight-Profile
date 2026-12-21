"""
migrate_to_pg.py

SQLite(lawsight_mvp.db) → PostgreSQL(lawsight) 데이터 마이그레이션.

실행 방법:
    cd c/scripts
    python migrate_to_pg.py

환경변수(.env)에 아래 값이 설정되어 있어야 합니다:
    PG_HOST, PG_PORT, PG_USER, PG_PASSWORD, PG_DATABASE
    SQLITE_DB_PATH
"""

import logging
import os
import sqlite3
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_DIR = os.path.abspath(os.path.join(_SCRIPTS_DIR, "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

import psycopg2
from app.core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

DDL = """
CREATE TABLE IF NOT EXISTS CASE_ (
    case_id       SERIAL PRIMARY KEY,
    case_number   TEXT UNIQUE,
    case_name     TEXT,
    court_name    TEXT,
    case_type     TEXT,
    decision_date TEXT
);

CREATE TABLE IF NOT EXISTS JUDGMENT (
    judgment_id SERIAL PRIMARY KEY,
    case_id     INTEGER REFERENCES CASE_(case_id) ON DELETE CASCADE,
    full_text   TEXT,
    order_text  TEXT,
    claim_text  TEXT,
    reason_text TEXT,
    key_nouns   TEXT
);

CREATE INDEX IF NOT EXISTS idx_judgment_case_id ON JUDGMENT(case_id);
"""


def migrate() -> None:
    logger.info("=== SQLite → PostgreSQL 마이그레이션 시작 ===")
    logger.info("  SQLite: %s", settings.SQLITE_DB_PATH)
    logger.info("  PostgreSQL: %s@%s:%s/%s", settings.PG_USER, settings.PG_HOST, settings.PG_PORT, settings.PG_DATABASE)

    # SQLite 읽기
    sqlite_conn = sqlite3.connect(settings.SQLITE_DB_PATH)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cur = sqlite_conn.cursor()

    sqlite_cur.execute("SELECT COUNT(*) FROM CASE_")
    case_count = sqlite_cur.fetchone()[0]
    sqlite_cur.execute("SELECT COUNT(*) FROM JUDGMENT")
    judgment_count = sqlite_cur.fetchone()[0]
    logger.info("SQLite 데이터: CASE_=%d건, JUDGMENT=%d건", case_count, judgment_count)

    # PostgreSQL 연결 및 DDL 실행
    pg_conn = psycopg2.connect(
        host=settings.PG_HOST,
        port=settings.PG_PORT,
        user=settings.PG_USER,
        password=settings.PG_PASSWORD,
        dbname=settings.PG_DATABASE,
    )
    pg_cur = pg_conn.cursor()

    logger.info("PostgreSQL 테이블 생성 중...")
    pg_cur.execute(DDL)
    pg_conn.commit()

    # 기존 데이터 수 확인
    pg_cur.execute("SELECT COUNT(*) FROM CASE_")
    existing = pg_cur.fetchone()[0]
    if existing > 0:
        logger.info("PostgreSQL에 이미 %d건 존재 — 중복 건너뜀 (INSERT ON CONFLICT DO NOTHING)", existing)

    # CASE_ 마이그레이션
    logger.info("CASE_ 마이그레이션 중...")
    sqlite_cur.execute("SELECT case_id, case_number, case_name, court_name, case_type, decision_date FROM CASE_")
    cases = sqlite_cur.fetchall()

    case_id_map: dict[int, int] = {}  # sqlite_id → pg_id
    inserted_cases = 0

    for row in cases:
        sqlite_id = row["case_id"]
        pg_cur.execute(
            """
            INSERT INTO CASE_ (case_number, case_name, court_name, case_type, decision_date)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (case_number) DO UPDATE SET
                case_name     = EXCLUDED.case_name,
                court_name    = EXCLUDED.court_name,
                case_type     = EXCLUDED.case_type,
                decision_date = EXCLUDED.decision_date
            RETURNING case_id
            """,
            (row["case_number"], row["case_name"], row["court_name"], row["case_type"], row["decision_date"]),
        )
        pg_id = pg_cur.fetchone()[0]
        case_id_map[sqlite_id] = pg_id
        inserted_cases += 1

        if inserted_cases % 500 == 0:
            logger.info("  CASE_ %d / %d 처리 완료...", inserted_cases, case_count)

    pg_conn.commit()
    logger.info("CASE_ 완료: %d건 삽입/갱신", inserted_cases)

    # JUDGMENT 마이그레이션
    logger.info("JUDGMENT 마이그레이션 중...")
    sqlite_cur.execute(
        "SELECT judgment_id, case_id, full_text, order_text, claim_text, reason_text, key_nouns FROM JUDGMENT"
    )
    judgments = sqlite_cur.fetchall()

    inserted_judgments = 0
    skipped = 0
    for row in judgments:
        pg_case_id = case_id_map.get(row["case_id"])
        if pg_case_id is None:
            skipped += 1
            continue
        pg_cur.execute(
            """
            INSERT INTO JUDGMENT (case_id, full_text, order_text, claim_text, reason_text, key_nouns)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (pg_case_id, row["full_text"], row["order_text"], row["claim_text"], row["reason_text"], row["key_nouns"]),
        )
        inserted_judgments += 1

        if inserted_judgments % 500 == 0:
            logger.info("  JUDGMENT %d / %d 처리 완료...", inserted_judgments, judgment_count)

    pg_conn.commit()
    logger.info("JUDGMENT 완료: %d건 삽입, %d건 스킵(case_id 없음)", inserted_judgments, skipped)

    # 최종 확인
    pg_cur.execute("SELECT COUNT(*) FROM CASE_")
    final_cases = pg_cur.fetchone()[0]
    pg_cur.execute("SELECT COUNT(*) FROM JUDGMENT")
    final_judgments = pg_cur.fetchone()[0]
    logger.info("=== 마이그레이션 완료 ===")
    logger.info("  PostgreSQL CASE_: %d건", final_cases)
    logger.info("  PostgreSQL JUDGMENT: %d건", final_judgments)

    pg_cur.close()
    pg_conn.close()
    sqlite_conn.close()


if __name__ == "__main__":
    migrate()
