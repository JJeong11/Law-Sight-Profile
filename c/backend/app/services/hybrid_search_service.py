# 하이브리드 검색 전용 서비스
# API 계층에서 직접 retriever를 호출하지 않도록 분리한다.

import re
import logging
from typing import List, Optional

import psycopg2
import psycopg2.extras

from app.retrievers.hybrid_retriever import HybridRetriever
from app.schemas.search import SearchFilter
from app.core.config import settings

logger = logging.getLogger(__name__)

# 판결 연도 범위
YEAR_RANGE_MAP = {
    "2020-2024": (2020, 2024),
    "2015-2019": (2015, 2019),
    "2010-2014": (2010, 2014),
}

# 법원 유형 → court_name 포함 키워드 (DB 실제값 기준)
COURT_TYPE_MAP = {
    "대법원":  ["대법원"],
    "고등법원": ["고등법원", "고법", "특허법원"],
    "지방법원": ["지방법원", "지법", "가정법원", "행정법원", "군사법원"],
}

# 사건 유형 → case_type 정확한 값 매핑 (DB 실제 값 기준)
CASE_TYPE_MAP = {
    "민사": ["민사", "가사"],
    "형사": ["형사"],
    "행정": ["일반행정", "세무", "선거,특별"],
}


def _get_conn():
    return psycopg2.connect(
        host=settings.PG_HOST,     port=settings.PG_PORT,
        user=settings.PG_USER,     password=settings.PG_PASSWORD,
        dbname=settings.PG_DATABASE,
    )


def _fetch_case_meta(case_ids: List[int]) -> dict:
    """PostgreSQL case_ 테이블에서 court_name, decision_date, case_type 조회.

    Returns:
        {case_id: {"court_name": ..., "decision_date": ..., "case_type": ...}}
    """
    if not case_ids:
        return {}
    conn = _get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT case_id, court_name, decision_date, case_type
        FROM case_
        WHERE case_id = ANY(%s)
        """,
        (case_ids,),
    )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return {int(r["case_id"]): dict(r) for r in rows}


class HybridSearchService:

    def __init__(self) -> None:
        self.retriever = HybridRetriever()

    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[SearchFilter] = None,
    ) -> List[dict]:
        """BM25 + Chroma 하이브리드 검색 + 필터 적용."""

        fetch_k = top_k * 5 if filters else top_k
        results = self.retriever.search(query=query, top_k=fetch_k)

        if filters:
            # PostgreSQL에서 추가 정보 조회
            case_ids = [r["case_id"] for r in results]
            case_meta = _fetch_case_meta(case_ids)

            # 각 결과에 court_name, decision_date, case_type 추가
            for r in results:
                meta = case_meta.get(r["case_id"], {})
                r["court_name"]    = meta.get("court_name", "")
                r["decision_date"] = meta.get("decision_date", "")
                r["case_type"]     = meta.get("case_type", "")

            results = self._apply_filters(results, filters)

        return results[:top_k]

    def search_reason(self, query: str, top_k: int = 5) -> List[dict]:
        """승소/패소 비교 전용 reason 청크 검색."""
        return self.retriever.search_reason_only(query=query, top_k=top_k)

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _apply_filters(self, results: List[dict], filters: SearchFilter) -> List[dict]:
        """검색 결과에 필터 순차 적용 — PostgreSQL 조회값 기준."""
        filtered = results

        # source_type 필터
        if filters.source_type:
            filtered = [r for r in filtered if r.get("source_type") == filters.source_type]

        # 법원 유형 필터 — court_name 기준
        if filters.court_type and filters.court_type in COURT_TYPE_MAP:
            keywords = COURT_TYPE_MAP[filters.court_type]
            filtered = [
                r for r in filtered
                if any(kw in (r.get("court_name") or "").strip() for kw in keywords)
            ]

        # 사건 유형 필터 — case_type 기준 (정확한 값 매핑)
        if filters.case_type and filters.case_type in CASE_TYPE_MAP:
            keywords = CASE_TYPE_MAP[filters.case_type]
            filtered = [
                r for r in filtered
                if (r.get("case_type") or "").strip() in keywords
            ]

        # 판결 연도 필터 — decision_date 기준
        if filters.year_range and filters.year_range in YEAR_RANGE_MAP:
            start_year, end_year = YEAR_RANGE_MAP[filters.year_range]
            filtered = self._filter_by_year(filtered, start_year, end_year)

        return filtered

    @staticmethod
    def _filter_by_year(results: List[dict], start: int, end: int) -> List[dict]:
        """decision_date(YYYY.MM.DD 또는 YYYY-MM-DD)에서 연도 추출 후 범위 필터링."""
        filtered = []
        for r in results:
            date_str = r.get("decision_date") or ""
            years = re.findall(r'\b(20\d{2}|19\d{2})\b', date_str)
            if years:
                if start <= int(years[0]) <= end:
                    filtered.append(r)
            else:
                filtered.append(r)
        return filtered
