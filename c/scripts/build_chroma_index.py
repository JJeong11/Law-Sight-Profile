"""
build_chroma_index.py(2026-05-29 전예원 수정 초안)

SQLite(lawsight_mvp.db)의 CASE_ · JUDGMENT 테이블을 읽어
ChromaRetriever.add_documents()를 통해 Chroma 벡터 DB에 임베딩을 저장

- 개인적인 메모

실행 방법 (c/scripts/ 기준):
    python build_chroma_index.py
    python build_chroma_index.py --db-path "D:/path/to/lawsight_mvp.db"
    python build_chroma_index.py --batch-size 20 --limit 100

주의사항?:
    - 실행 전 requirements.txt 패키지가 설치되어 있어야 한다.
    - 임베딩 모델(jhgan/ko-sbert-nli) 최초 실행 시 약 400MB 다운로드된다.
    - Chroma DB 저장 위치: c/backend/data/indices/chroma/
"""

import argparse
import logging
import os
import sys
from typing import List, Set

from tqdm import tqdm

# ── 백엔드 패키지 경로 추가 ──────────────────────────────────────
# 이 스크립트는 c/scripts/ 에 위치하므로 c/backend 를 sys.path에 추가
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_DIR = os.path.abspath(os.path.join(_SCRIPTS_DIR, "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.core.config import settings                                    # noqa: E402
from app.retrievers.chroma_retriever import COLLECTION_NAME, ChromaRetriever  # noqa: E402
from app.db.connection import get_connection  # noqa: E402

# ── 로거 설정 ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── 청크 타입 매핑 (실제 SQLite 컬럼명 → CHUNK_TYPE 코드) ─────────
CHUNK_COLUMNS = [
    ("order_text",  "order",  0),   # 주문
    ("claim_text",  "claim",  1),   # 청구취지
    ("reason_text", "reason", 2),   # 이유
]


def load_cases_from_db(limit: int = 0) -> List[dict]:
    """CASE_ JOIN JUDGMENT 로 판례+판결문 데이터를 로드한다 (SQLite/PostgreSQL 공용)."""
    limit_clause = f"LIMIT {limit}" if limit > 0 else ""
    sql = f"""
        SELECT
            c.case_id,
            c.case_number,
            c.case_name,
            c.court_name,
            c.case_type,
            c.decision_date,
            j.order_text,
            j.claim_text,
            j.reason_text
        FROM CASE_ c
        JOIN JUDGMENT j ON j.judgment_id = (
            SELECT MIN(judgment_id) FROM JUDGMENT
            WHERE case_id = c.case_id
        )
        {limit_clause}
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql)
        if settings.DB_TYPE == "postgresql":
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        else:
            rows = [dict(r) for r in cur.fetchall()]
        logger.info("DB(%s)에서 %d건의 판례를 로드했습니다.", settings.DB_TYPE, len(rows))
        return rows
    finally:
        conn.close()


def rows_to_chunks(cases: List[dict]) -> List[dict]:
    """
    판례 목록에서 섹션(order / claim / reason)별로 청크를 생성.
    빈 텍스트는 건너뛰기기

    ChromaRetriever.add_documents() 가 요구하는 키:
        case_id, chunk_type, chunk_index, chunk_text, title, source_type
    """
    chunks = []

    for case in cases:
        case_id   = case["case_id"]
        title     = case["case_name"] or f"판례 {case_id}"

        for col_name, chunk_type, chunk_index in CHUNK_COLUMNS:
            text = (case.get(col_name) or "").strip()
            if not text:
                continue

            chunks.append({
                "case_id":     int(case_id),
                "chunk_type":  chunk_type,
                "chunk_index": chunk_index,
                "chunk_text":  text,
                "title":       title,
                "source_type": "precedent",
            })

    logger.info("총 %d개의 청크를 생성했습니다.", len(chunks))
    return chunks


def get_existing_ids(retriever: "ChromaRetriever") -> Set[str]:
    """현재 Chroma 컬렉션에 저장된 모든 ID를 반환한다."""
    count = retriever.count()
    if count == 0:
        return set()
    result = retriever.collection.get(include=[])
    return set(result["ids"])


def build_index(
    batch_size: int = 50,
    limit: int = 0,
    reset: bool = False,
    resume: bool = True,
) -> None:
    """
    Chroma 인덱스를 빌드한다.

    Args:
        batch_size : 한 번에 Chroma에 추가할 청크 수 (메모리 절약)
        limit      : 로드할 최대 판례 수 (0=전체)
        reset      : True이면 기존 컬렉션을 삭제하고 재생성
        resume     : True이면 이미 인덱싱된 ID를 건너뜀 (기본값: True)
    """
    retriever = ChromaRetriever()

    if reset:
        logger.info("기존 Chroma 컬렉션을 초기화합니다.")
        retriever.client.delete_collection(COLLECTION_NAME)
        retriever = ChromaRetriever()

    existing = retriever.count()
    logger.info("현재 Chroma 컬렉션 문서 수: %d", existing)

    # ── 이미 인덱싱된 ID 수집 (resume 모드) ─────────────────────
    existing_ids: Set[str] = set()
    if resume and existing > 0 and not reset:
        logger.info("기존 인덱스 ID 조회 중... (이어쓰기 모드)")
        existing_ids = get_existing_ids(retriever)
        logger.info("건너뛸 기존 문서 수: %d", len(existing_ids))

    # ── 데이터 로드 ──────────────────────────────────────────────
    cases  = load_cases_from_db(limit=limit)
    chunks = rows_to_chunks(cases)

    if not chunks:
        logger.warning("추가할 청크가 없습니다. DB를 확인해 주세요.")
        return

    # ── 이미 처리된 청크 제외 ────────────────────────────────────
    if existing_ids:
        before = len(chunks)
        chunks = [
            c for c in chunks
            if f"case_{c['case_id']}_{c['chunk_type']}" not in existing_ids
        ]
        skipped = before - len(chunks)
        logger.info("이미 인덱싱된 %d개 청크 건너뜀 → 처리 대상: %d개", skipped, len(chunks))

    if not chunks:
        logger.info("모든 청크가 이미 인덱싱되어 있습니다.")
        logger.info("최종 Chroma 총 문서 수: %d", retriever.count())
        return

    # ── 배치 단위로 Chroma에 추가 (tqdm 진행률 표시) ─────────────
    total   = len(chunks)
    success = 0
    batches = list(range(0, total, batch_size))

    with tqdm(total=total, unit="청크", desc="Chroma 인덱싱") as pbar:
        for start in batches:
            batch = chunks[start : start + batch_size]
            end   = min(start + batch_size, total)

            try:
                retriever.add_documents(batch)
                success += len(batch)
                pbar.update(len(batch))
                pbar.set_postfix({"완료": success, "전체": total})
            except Exception as exc:  # noqa: BLE001
                logger.error("  배치 추가 실패 (%d~%d): %s", start, end, exc)
                pbar.update(len(batch))

    logger.info(
        "인덱스 빌드 완료 — 추가 성공: %d / 처리 대상: %d | Chroma 총 문서 수: %d",
        success,
        total,
        retriever.count(),
    )


# ── CLI 진입점 ────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(
        description="SQLite 판례 데이터를 Chroma 벡터 DB에 인덱싱합니다."
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="배치 크기 (기본값: 50)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="로드할 최대 판례 수 (0=전체, 기본값: 0)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="기존 Chroma 컬렉션을 초기화하고 재빌드",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="이어쓰기 비활성화 (이미 인덱싱된 것도 재처리)",
    )
    args = parser.parse_args()

    logger.info("=== Chroma 인덱스 빌드 시작 ===")
    logger.info("  DB_TYPE   : %s", settings.DB_TYPE)
    if settings.DB_TYPE == "sqlite":
        logger.info("  SQLite 경로: %s", settings.SQLITE_DB_PATH)
    else:
        logger.info("  PostgreSQL : %s:%s/%s", settings.PG_HOST, settings.PG_PORT, settings.PG_DATABASE)
    logger.info("  배치 크기 : %d", args.batch_size)
    logger.info("  판례 제한 : %s", args.limit if args.limit else "전체")
    logger.info("  초기화    : %s", "예" if args.reset else "아니오")
    logger.info("  이어쓰기  : %s", "아니오" if args.no_resume else "예")

    build_index(
        batch_size=args.batch_size,
        limit=args.limit,
        reset=args.reset,
        resume=not args.no_resume,
    )


if __name__ == "__main__":
    main()
