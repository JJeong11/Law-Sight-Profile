# 분석 관련 API 라우터
# 사건 분석, 판례 상세 조회, 승소·패소 비교, IRAC 리포트

import traceback

from fastapi import APIRouter, HTTPException

from app.schemas.analysis  import CaseAnalysisRequest, CaseAnalysisResponse
from app.schemas.precedent import PrecedentDetailRequest, PrecedentDetailResponse
from app.schemas.win_loss  import WinLossComparisonRequest, WinLossComparisonResponse
from app.schemas.irac_report import IRACReportRequest, IRACReportResponse

from app.services.irac_service                import IRACService
from app.services.precedent_service           import PrecedentService
from app.services.win_loss_comparison_service import WinLossComparisonService
from app.services.irac_report_service         import IRACReportService

router = APIRouter()


# ==========================================
# 사건 분석
# ==========================================

@router.post("/case", response_model=CaseAnalysisResponse)
def analyze_case(request: CaseAnalysisRequest) -> CaseAnalysisResponse:
    """사건 내용을 입력받아 IRAC 분석 결과를 반환한다."""
    try:
        service = IRACService()
        result = service.analyze_case(
            case_text=request.case_text,
            top_k=request.top_k,
            use_hybrid=request.use_hybrid,
        )
        return CaseAnalysisResponse(**result)
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# ==========================================
# 판례 상세 조회
# ==========================================

@router.post("/precedents/detail", response_model=PrecedentDetailResponse)
def get_precedent_detail(request: PrecedentDetailRequest) -> PrecedentDetailResponse:
    """case_id와 검색 쿼리를 받아 판례 상세 정보 및 유사도를 반환한다."""
    try:
        service = PrecedentService()
        result = service.get_precedent_detail(
            case_id=request.case_id,
            search_query=request.search_query,
        )
        if result is None:
            raise HTTPException(status_code=404, detail="판례를 찾을 수 없습니다.")
        return PrecedentDetailResponse(**result)
    except HTTPException:
        raise
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# ==========================================
# 승소·패소 판례 비교
# ==========================================

@router.post("/precedents/win-loss", response_model=WinLossComparisonResponse)
def compare_win_loss_precedents(request: WinLossComparisonRequest) -> WinLossComparisonResponse:
    """검색 쿼리 기반으로 승소·패소 판례를 비교 분석한다."""
    try:
        service = WinLossComparisonService()
        result = service.prepare_comparison(comparison_query=request.comparison_query)
        return WinLossComparisonResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# ==========================================
# IRAC 전략 리포트
# ==========================================

@router.post("/irac-report", response_model=IRACReportResponse)
def generate_irac_report(request: IRACReportRequest) -> IRACReportResponse:
    """승패 판례 비교 기반으로 IRAC 전략 리포트를 생성한다."""
    try:
        service = IRACReportService()
        result = service.generate_report(
            comparison_query=request.comparison_query,
            top_issue=request.top_issue.model_dump(),
            win_precedent=request.win_precedent.model_dump(),
            loss_precedent=request.loss_precedent.model_dump(),     
            win_similarity_percent=request.win_similarity_percent,
            loss_similarity_percent=request.loss_similarity_percent,
        )
        return IRACReportResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
