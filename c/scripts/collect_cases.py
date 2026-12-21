"""
collect_cases.py

open.law.go.kr(법제처) DRF API로 판례를 수집해 SQLite DB에 저장한다.

실행 방법 (c/scripts/ 기준):
    python collect_cases.py                      # 기본 500건 수집
    python collect_cases.py --target 200         # 200건만 수집
    python collect_cases.py --db-path "D:/..."   # DB 경로 직접 지정

동작 방식:
    - 여러 검색어를 순환하며 판례 목록을 수집 (페이지당 최대 100건)
    - CASE_.case_number UNIQUE 제약으로 중복 자동 방지 (INSERT OR IGNORE)
    - 본문 없는 판례(미등록 or 비공개)는 건너뜀
    - 요청 간 0.5초 딜레이로 API Rate Limit 준수
    - target 건수 달성 즉시 종료

API 키:
    c/backend/.env 의 LAW_API_KEY 에서 읽음
"""

import argparse
import html
import logging
import os
import re
import sqlite3
import sys
import time
import xml.etree.ElementTree as ET
from typing import Optional

import psycopg2
import psycopg2.extras
import requests
import urllib3

# 백엔드 패키지 경로 추가 (config의 SQLITE_DB_PATH 기본값 사용)
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
_BACKEND_DIR = os.path.abspath(os.path.join(_SCRIPTS_DIR, "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.core.config import settings  # noqa: E402

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── 검색어 목록 (다양한 판례 유형 커버) ──────────────────────────────
SEARCH_QUERIES = [
    "손해배상",
    "계약해제",
    "임금체불",
    "사기죄",
    "업무상과실치상",
    "이혼청구",
    "재산분할",
    "명예훼손",
    "부동산등기",
    "교통사고",
    "채무불이행",
    "소유권이전",
    "불법행위",
    "상속재산",
    "근로기준법",
]

DISPLAY_PER_PAGE = 100   # API 최대값


def _collect_one_query(
    conn: sqlite3.Connection,
    session: requests.Session,
    api_key: str,
    query: str,
    target: int,
) -> tuple[int, int, int]:
    """단일 키워드로 target건 수집. (saved, skipped_dup, skipped_empty) 반환."""
    saved = 0
    skipped_dup = 0
    skipped_empty = 0

    for page in range(1, 101):   # 최대 100페이지(10,000건) 순회
        if saved >= target:
            break

        cases, total = get_case_list(session, api_key, query, page)
        if not cases:
            logger.info("[%s] 더 이상 결과 없음 (page=%d)", query, page)
            break

        logger.info(
            "[%s] 페이지 %d — %d건 수신 (전체 %d건 / 목표 %d건)",
            query, page, len(cases), total, target,
        )

        for meta in cases:
            if saved >= target:
                break

            prec_id = meta.get("판례일련번호")
            case_number = meta.get("사건번호", "?")

            detail = get_case_detail(session, api_key, prec_id)
            time.sleep(0.5)

            if detail is None or detail.tag in ("Law", "Response"):
                skipped_empty += 1
                continue

            raw_text = detail.findtext("판례내용") or ""
            full_text = strip_html(raw_text)
            if not full_text.strip():
                skipped_empty += 1
                continue

            meta["법원명"] = detail.findtext("법원명") or ""
            parsed = parse_judgment(full_text)
            parsed["전문"] = full_text
            parsed["핵심명사"] = ""

            if save_case(conn, meta, parsed):
                saved += 1
                logger.info(
                    "  [%s %d/%d] 저장 — %s (%s)",
                    query, saved, target, case_number, meta.get("사건종류명", ""),
                )
            else:
                skipped_dup += 1

        if page * DISPLAY_PER_PAGE >= total:
            break

    return saved, skipped_dup, skipped_empty


def _make_session() -> requests.Session:
    # 법제처 DRF API는 http:// 로 정상 동작하므로 별도 SSL 설정 불필요
    return requests.Session()


# ── 텍스트 처리 ──────────────────────────────────────────────────────
def strip_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def parse_judgment(full_text: str) -> dict:
    result = {"주문": "", "청구취지": "", "이유": ""}
    if not full_text.strip():
        return result

    sections = re.split(
        r"[【<\[]\s*(주\s*문|청\s*구\s*취\s*지|이\s*유)\s*[】>\]]",
        full_text,
    )

    def _norm(k: str) -> str:
        return re.sub(r"\s+", "", k)

    for i in range(1, len(sections) - 1, 2):
        key = _norm(sections[i])
        if key in result:
            result[key] = sections[i + 1].strip()

    return result


# ── DB ───────────────────────────────────────────────────────────────
def _is_pg() -> bool:
    return settings.DB_TYPE.lower() == "postgresql"


def init_db(db_path: str):
    """DB_TYPE에 따라 SQLite 또는 PostgreSQL 커넥션 반환."""
    if _is_pg():
        conn = psycopg2.connect(
            host=settings.PG_HOST,
            port=settings.PG_PORT,
            user=settings.PG_USER,
            password=settings.PG_PASSWORD,
            dbname=settings.PG_DATABASE,
        )
        return conn
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS CASE_ (
            case_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            case_number   TEXT UNIQUE,
            case_name     TEXT,
            court_name    TEXT,
            case_type     TEXT,
            decision_date TEXT
        );
        CREATE TABLE IF NOT EXISTS JUDGMENT (
            judgment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id      INTEGER REFERENCES CASE_(case_id),
            full_text    TEXT,
            order_text   TEXT,
            claim_text   TEXT,
            reason_text  TEXT,
            key_nouns    TEXT
        );
    """)
    conn.commit()
    return conn


def existing_count(conn) -> int:
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM case_")
    return cur.fetchone()[0]


def save_case(conn, meta: dict, parsed: dict) -> bool:
    """저장 성공 True / 중복·오류 False"""
    cur = conn.cursor()
    try:
        if _is_pg():
            cur.execute(
                """INSERT INTO case_
                   (case_number, case_name, court_name, case_type, decision_date)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (case_number) DO NOTHING
                   RETURNING case_id""",
                (
                    meta.get("사건번호"),
                    meta.get("사건명"),
                    meta.get("법원명", ""),
                    meta.get("사건종류명"),
                    meta.get("선고일자"),
                ),
            )
            row = cur.fetchone()
            if row is None:
                conn.rollback()
                return False  # 중복
            case_id = row[0]
            cur.execute(
                """INSERT INTO judgment
                   (case_id, full_text, order_text, claim_text, reason_text, key_nouns)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (
                    case_id,
                    parsed.get("전문", ""),
                    parsed.get("주문", ""),
                    parsed.get("청구취지", ""),
                    parsed.get("이유", ""),
                    parsed.get("핵심명사", ""),
                ),
            )
        else:
            cur.execute(
                """INSERT OR IGNORE INTO CASE_
                   (case_number, case_name, court_name, case_type, decision_date)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    meta.get("사건번호"),
                    meta.get("사건명"),
                    meta.get("법원명", ""),
                    meta.get("사건종류명"),
                    meta.get("선고일자"),
                ),
            )
            case_id = cur.lastrowid
            if not case_id:
                return False
            cur.execute(
                """INSERT INTO JUDGMENT
                   (case_id, full_text, order_text, claim_text, reason_text, key_nouns)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    case_id,
                    parsed.get("전문", ""),
                    parsed.get("주문", ""),
                    parsed.get("청구취지", ""),
                    parsed.get("이유", ""),
                    parsed.get("핵심명사", ""),
                ),
            )
        conn.commit()
        return True
    except Exception as exc:
        logger.error("저장 오류: %s", exc)
        conn.rollback()
        return False


# ── API 호출 ─────────────────────────────────────────────────────────
def get_case_list(
    session: requests.Session,
    api_key: str,
    query: str,
    page: int,
    display: int = DISPLAY_PER_PAGE,
) -> tuple[list, int]:
    """(cases, total_count) 반환. 인증 실패 또는 파싱 오류 시 ([], 0)."""
    try:
        resp = session.get(
            "http://www.law.go.kr/DRF/lawSearch.do",
            params={
                "OC": api_key, "target": "prec", "type": "XML",
                "display": display, "page": page, "query": query,
            },
            headers={"User-Agent": "Mozilla/5.0"},
            verify=False,
            timeout=15,
        )
        root = ET.fromstring(resp.text)
    except Exception as exc:
        logger.warning("목록 요청 실패 (query=%s, page=%d): %s", query, page, exc)
        return [], 0

    if root.tag == "Response":
        logger.error("API 인증 실패 — IP 등록 여부 확인 필요")
        return [], 0

    total = int(root.findtext("totalCnt") or 0)
    cases = [
        {
            "판례일련번호": p.findtext("판례일련번호"),
            "사건명":       p.findtext("사건명"),
            "사건번호":     p.findtext("사건번호"),
            "선고일자":     p.findtext("선고일자"),
            "사건종류명":   p.findtext("사건종류명"),
        }
        for p in root.findall("prec")
    ]
    return cases, total


def get_case_detail(
    session: requests.Session,
    api_key: str,
    prec_id: str,
) -> Optional[ET.Element]:
    try:
        resp = session.get(
            "http://www.law.go.kr/DRF/lawService.do",
            params={"OC": api_key, "target": "prec", "ID": prec_id, "type": "XML"},
            headers={"User-Agent": "Mozilla/5.0"},
            verify=False,
            timeout=15,
        )
        return ET.fromstring(resp.text)
    except Exception as exc:
        logger.warning("상세 요청 실패 (ID=%s): %s", prec_id, exc)
        return None


# ── 메인 수집 로직 ───────────────────────────────────────────────────
def collect(db_path: str, target: int, api_key: str, queries_override=None) -> None:
    """기존 순환 방식: SEARCH_QUERIES를 돌며 target건 채울 때까지 수집."""
    conn = init_db(db_path)
    session = _make_session()
    queries = queries_override if queries_override else SEARCH_QUERIES

    before = existing_count(conn)
    logger.info("수집 시작 — 현재 DB: %d건 / 목표 추가: %d건", before, target)

    saved = 0
    skipped_dup = 0
    skipped_empty = 0
    query_idx = 0

    while saved < target:
        query = queries[query_idx % len(queries)]
        query_idx += 1

        s, d, e = _collect_one_query(conn, session, api_key, query, target - saved)
        saved += s
        skipped_dup += d
        skipped_empty += e

        if query_idx >= len(queries) and saved < target:
            logger.info("쿼리 목록 재순환 (현재 저장: %d/%d)", saved, target)

    conn.close()
    after = before + saved
    logger.info(
        "=== 수집 완료 ===  저장: %d건 / 중복 건너뜀: %d건 / 본문 없음: %d건",
        saved, skipped_dup, skipped_empty,
    )
    logger.info("DB 총 판례 수: %d건 → %d건  (%s)", before, after, db_path)


def collect_per_keyword(
    db_path: str,
    queries: list[str],
    per_keyword: int,
    api_key: str,
) -> None:
    """키워드별로 per_keyword건씩 수집하고 키워드별 진행 상황을 출력한다."""
    conn = init_db(db_path)
    session = _make_session()

    before = existing_count(conn)
    logger.info(
        "=== 키워드별 수집 시작 ===  현재 DB: %d건 / 키워드: %s / 키워드당 목표: %d건",
        before, queries, per_keyword,
    )

    total_saved = 0
    total_dup = 0
    total_empty = 0
    summary_rows = []

    for query in queries:
        logger.info("─── [%s] 수집 시작 ───", query)
        s, d, e = _collect_one_query(conn, session, api_key, query, per_keyword)
        total_saved += s
        total_dup += d
        total_empty += e
        summary_rows.append((query, s, d, e))
        logger.info(
            "─── [%s] 완료 — 신규: %d건 / 중복: %d건 / 본문없음: %d건 ───",
            query, s, d, e,
        )

    conn.close()
    after = before + total_saved

    logger.info("")
    logger.info("=== 키워드별 수집 결과 ===")
    logger.info("%-12s  %6s  %6s  %8s", "키워드", "신규", "중복", "본문없음")
    logger.info("─" * 40)
    for query, s, d, e in summary_rows:
        logger.info("%-12s  %6d  %6d  %8d", query, s, d, e)
    logger.info("─" * 40)
    logger.info("%-12s  %6d  %6d  %8d", "합계", total_saved, total_dup, total_empty)
    logger.info("")
    logger.info("DB 총 판례 수: %d건 → %d건  (%s)", before, after, db_path)


# ── CLI ──────────────────────────────────────────────────────────────
def main() -> None:
    # .env에서 API 키 읽기 (config.py가 load_dotenv를 이미 호출함)
    api_key = os.getenv("LAW_API_KEY", "")
    if not api_key:
        logger.error(".env에 LAW_API_KEY가 없습니다.")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="법제처 API 판례 수집 스크립트")
    parser.add_argument(
        "--db-path",
        default=settings.SQLITE_DB_PATH,
        help="SQLite DB 경로 (기본값: config의 SQLITE_DB_PATH)",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=500,
        help="추가로 수집할 총 판례 수 (기본값: 500, --per-keyword 미사용 시 적용)",
    )
    parser.add_argument(
        "--queries",
        type=str,
        nargs="+",
        default=None,
        help="공백 구분 검색 키워드 (예: 임금체불 부당해고). 미지정 시 내장 목록 사용",
    )
    parser.add_argument(
        "--per-keyword",
        type=int,
        default=None,
        dest="per_keyword",
        help="키워드당 수집 건수. 지정 시 --queries 키워드별로 각각 이 수만큼 수집",
    )
    args = parser.parse_args()

    logger.info("=== 판례 수집 시작 ===")
    logger.info("  DB 경로  : %s", args.db_path)
    logger.info("  API 키   : %s***", api_key[:6])

    if args.per_keyword is not None:
        queries = args.queries if args.queries else SEARCH_QUERIES
        logger.info("  모드     : 키워드별 수집 / 키워드: %s / 건당: %d", queries, args.per_keyword)
        collect_per_keyword(
            db_path=args.db_path,
            queries=queries,
            per_keyword=args.per_keyword,
            api_key=api_key,
        )
    else:
        queries_override = args.queries if args.queries else None
        collect(db_path=args.db_path, target=args.target, api_key=api_key,
                queries_override=queries_override)


if __name__ == "__main__":
    main()
