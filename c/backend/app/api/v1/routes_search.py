# 문서 검색 관련 API 라우터

from typing import List

from fastapi import APIRouter, HTTPException

from app.schemas.search import (
    SearchRequest,
    SearchResponse,
    SimilarityRequest,
    SimilarityResponse,
)
from app.services.hybrid_search_service import HybridSearchService

router = APIRouter()


@router.post("/", response_model=SearchResponse)
def search_documents(request: SearchRequest) -> SearchResponse:
    """키워드/질문 기반 문서 검색 + 필터 적용 API."""
    try:
        service = HybridSearchService()
        results = service.search(
            query=request.query,
            top_k=request.top_k,
            filters=request.filters,
        )
        return SearchResponse(
            query=request.query,
            results=results,
            total=len(results),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/similarity", response_model=List[SimilarityResponse])
def get_similarity(request: SimilarityRequest) -> List[SimilarityResponse]:
    """유사도 % 전용 반환 API — 프론트엔드 유사도 UI용."""
    try:
        service = HybridSearchService()
        results = service.search(query=request.query, top_k=request.top_k)
        return [
            SimilarityResponse(
                case_id=r["case_id"],
                title=r.get("title", ""),
                similarity_percent=r.get("similarity_percent"),
            )
            for r in results
        ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
