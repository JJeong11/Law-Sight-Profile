# 검색 요청/응답 스키마

from typing import List, Optional
from pydantic import BaseModel


class SearchFilter(BaseModel):
    """검색 필터 — 프론트엔드 필터 UI 기준."""
    court_type:   Optional[str] = None   # "대법원" | "지방법원" | "국세청"
    year_range:   Optional[str] = None   # "2020-2024" | "2015-2019" | "2010-2014"
    case_type:    Optional[str] = None   # "민사" | "형사" | "행정"
    source_type:  Optional[str] = None   # "precedent" | "law"


class SearchRequest(BaseModel):
    query:   str
    top_k:   int = 5
    filters: Optional[SearchFilter] = None   # 필터 없으면 전체 검색


class SearchResultItem(BaseModel):
    case_id:     int
    chunk_type:  str = ""
    chunk_index: int = 0
    title:       str
    source_type: str
    score:       float
    similarity_percent: Optional[float] = None
    snippet:     str
    embedding_model: str = ""


class SearchResponse(BaseModel):
    query:   str
    results: List[SearchResultItem]
    total:   int = 0   # 필터 적용 후 결과 수


class SimilarityRequest(BaseModel):
    query: str
    top_k: int = 5


class SimilarityResponse(BaseModel):
    case_id:            int
    title:              str
    similarity_percent: Optional[float] = None
