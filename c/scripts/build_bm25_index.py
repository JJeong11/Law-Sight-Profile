"""
build_bm25_index.py
 
SQLite(lawsight_mvp.db)의 CASE_ · JUDGMENT 테이블을 읽어
BM25Okapi 인덱스를 pickle 파일로 저장한다.
 
실행 방법 (c/scripts/ 기준):
    python build_bm25_index.py
    python build_bm25_index.py --db-path "D:/path/to/lawsight_mvp.db"
 
저장 위치: c/backend/app/data/indices/bm25/bm25.pkl
 
pickle 구조:
    {
        "bm25": BM25Okapi,          # rank-bm25 인덱스 객체
        "meta": [                   # 청크별 메타데이터 (bm25 코퍼스와 동일 순서)
            {
                "case_id":     int,
                "chunk_index": int,
                "chunk_type":  str,  # "order" | "claim" | "reason"
                "title":       str,
                "source_type": str,  # "precedent"
                "snippet":     str,  # chunk_text 앞 300자
            }
        ]
    }
"""
 
import argparse
import logging
import os
import pickle
import sys
from typing import List
 
# 백엔드 패키지 경로 추가
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_DIR = os.path.abspath(os.path.join(_SCRIPTS_DIR, "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)
 
from rank_bm25 import BM25Okapi             # noqa: E402
from app.core.config import settings        # noqa: E402
from app.db.connection import get_connection  # noqa: E402
 
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)
 
CHUNK_COLUMNS = [
    ("reason_text", "reason", 2),
]
 
 
def load_cases() -> List[dict]:
    SQL = """
        SELECT
            c.case_id,
            c.case_name,
            j.reason_text
        FROM CASE_ c
        JOIN JUDGMENT j ON j.case_id = c.case_id
        WHERE j.reason_text IS NOT NULL
          AND LENGTH(TRIM(j.reason_text)) > 0
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(SQL)
        if settings.DB_TYPE == "postgresql":
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        else:
            rows = [dict(r) for r in cur.fetchall()]
        logger.info("DB(%s)에서 %d건의 판례를 로드했습니다.", settings.DB_TYPE, len(rows))
        return rows
    finally:
        conn.close()
 
 
def build_index() -> None:
    cases = load_cases()
 
    corpus_texts: List[List[str]] = []
    corpus_meta: List[dict] = []
 
    for case in cases:
        case_id = int(case["case_id"])
        title = case["case_name"] or f"판례 {case_id}"
 
        for col_name, chunk_type, chunk_index in CHUNK_COLUMNS:
            text = (case.get(col_name) or "").strip()
            if not text:
                continue
 
            tokens = text.split()
            corpus_texts.append(tokens)
            corpus_meta.append({
                "case_id":     case_id,
                "chunk_index": chunk_index,
                "chunk_type":  chunk_type,
                "title":       title,
                "source_type": "precedent",
                "snippet":     text[:300],
            })
 
    if not corpus_texts:
        logger.warning("추가할 청크가 없습니다. DB를 확인해 주세요.")
        return
 
    logger.info("총 %d개의 청크로 BM25 인덱스를 빌드합니다.", len(corpus_texts))
    bm25 = BM25Okapi(corpus_texts)
 
    os.makedirs(settings.BM25_INDEX_DIR, exist_ok=True)
    index_path = os.path.join(settings.BM25_INDEX_DIR, "bm25.pkl")
 
    with open(index_path, "wb") as f:
        pickle.dump({"bm25": bm25, "meta": corpus_meta}, f)
 
    logger.info("BM25 인덱스 저장 완료: %s", index_path)
    logger.info("인덱스 빌드 완료 — 청크 수: %d", len(corpus_meta))
 
 
def main() -> None:
    parser = argparse.ArgumentParser(description="판례 데이터를 BM25 인덱스로 저장합니다.")
    parser.parse_args()
 
    logger.info("=== BM25 인덱스 빌드 시작 ===")
    logger.info("  DB_TYPE: %s", settings.DB_TYPE)
    if settings.DB_TYPE == "sqlite":
        logger.info("  SQLite 경로: %s", settings.SQLITE_DB_PATH)
    else:
        logger.info("  PostgreSQL: %s:%s/%s", settings.PG_HOST, settings.PG_PORT, settings.PG_DATABASE)
    build_index()
 
 
if __name__ == "__main__":
    main()
 