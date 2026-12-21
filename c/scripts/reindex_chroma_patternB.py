"""
Pattern B 대상 case_id 35건 Chroma 재인덱싱
- reindex_needed.txt에서 case_id 읽어 PostgreSQL에서 최신 데이터 로드
- ChromaRetriever.add_documents() (upsert) 로 기존 엔트리 덮어쓰기
"""
import os
import sys
import logging
from tqdm import tqdm

# ── 백엔드 경로 추가 ─────────────────────────────────────────────
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_DIR = os.path.abspath(os.path.join(_SCRIPTS_DIR, "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.core.config import settings
from app.retrievers.chroma_retriever import ChromaRetriever
from app.db.connection import get_connection

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

REINDEX_PATH = os.path.join(_SCRIPTS_DIR, "..", "backend", "reindex_needed.txt")
CHUNK_COLUMNS = [
    ("order_text",  "order",  0),
    ("claim_text",  "claim",  1),
    ("reason_text", "reason", 2),
]


def read_target_case_ids(path: str) -> list[int]:
    ids = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Chroma") or line.startswith("Pattern") \
                    or line.startswith("=") or line.startswith("case_id") or line.startswith("-"):
                continue
            parts = line.split()
            if parts and parts[0].isdigit():
                ids.append(int(parts[0]))
    return ids


def load_cases_by_ids(case_ids: list[int]) -> list[dict]:
    sql = """
        SELECT
            c.case_id, c.case_number, c.case_name, c.court_name,
            c.case_type, c.decision_date,
            j.order_text, j.claim_text, j.reason_text
        FROM case_ c
        JOIN judgment j ON j.judgment_id = (
            SELECT MIN(judgment_id) FROM judgment WHERE case_id = c.case_id
        )
        WHERE c.case_id = ANY(%s)
        ORDER BY c.case_id
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, (case_ids,))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        conn.close()


def rows_to_chunks(cases: list[dict]) -> list[dict]:
    chunks = []
    for case in cases:
        title = case.get("case_name") or f"판례 {case['case_id']}"
        for col_name, chunk_type, chunk_index in CHUNK_COLUMNS:
            text = (case.get(col_name) or "").strip()
            if not text:
                continue
            chunks.append({
                "case_id":     int(case["case_id"]),
                "chunk_type":  chunk_type,
                "chunk_index": chunk_index,
                "chunk_text":  text,
                "title":       title,
                "source_type": "precedent",
            })
    return chunks


def main():
    logger.info("=== Pattern B Chroma 재인덱싱 시작 ===")
    logger.info("DB: %s  /  Chroma: %s", settings.DB_TYPE, settings.CHROMA_DB_DIR)

    # ── 1. 대상 case_id 로드 ────────────────────────────────────
    target_ids = read_target_case_ids(REINDEX_PATH)
    logger.info("재인덱싱 대상 case_id: %d건", len(target_ids))

    # ── 2. Chroma 초기화 및 현재 건수 ────────────────────────────
    retriever = ChromaRetriever()
    before_count = retriever.count()
    logger.info("재인덱싱 전 Chroma 총 문서 수: %d", before_count)

    # ── 3. DB에서 최신 데이터 로드 ────────────────────────────────
    cases = load_cases_by_ids(target_ids)
    logger.info("DB에서 로드된 판례: %d건", len(cases))

    if len(cases) != len(target_ids):
        loaded_ids = {c["case_id"] for c in cases}
        missing = [i for i in target_ids if i not in loaded_ids]
        logger.warning("DB에서 찾지 못한 case_id: %s", missing)

    # ── 4. 청크 생성 ─────────────────────────────────────────────
    chunks = rows_to_chunks(cases)
    logger.info("생성된 청크: %d개", len(chunks))

    if not chunks:
        logger.error("청크가 없습니다. DB를 확인하세요.")
        return

    # ── 5. Chroma upsert (배치 50) ───────────────────────────────
    BATCH_SIZE = 50
    success = 0
    with tqdm(total=len(chunks), unit="청크", desc="Chroma 재인덱싱") as pbar:
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            try:
                retriever.add_documents(batch)
                success += len(batch)
            except Exception as e:
                logger.error("배치 실패 (%d~%d): %s", start, start + len(batch), e)
            pbar.update(len(batch))
            pbar.set_postfix({"완료": success})

    # ── 6. 결과 확인 ─────────────────────────────────────────────
    after_count = retriever.count()
    logger.info("=== 재인덱싱 완료 ===")
    logger.info("  대상 case_id : %d건", len(target_ids))
    logger.info("  upsert 청크  : %d개 (성공 %d개)", len(chunks), success)
    logger.info("  Chroma 문서 수: %d → %d", before_count, after_count)


if __name__ == "__main__":
    main()
