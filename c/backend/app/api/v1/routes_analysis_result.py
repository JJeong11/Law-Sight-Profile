# app/api/v1/routes_analysis_result.py
# IRAC 리포트 저장/조회/내보내기 API 라우터 — 인증 필수
# 새 IRAC 리포트 방식 (비교 분석) 기준

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.deps import get_current_user
from app.schemas.analysis_result import (
    IRACReportSaveRequest,
    IRACReportSaveResponse,
    IRACReportResultResponse,
    IRACReportListResponse,
)
from app.services.analysis_save_service import AnalysisSaveService
from app.services.pdf_service import generate_irac_pdf

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/save", response_model=IRACReportSaveResponse)
def save_report(
    request: IRACReportSaveRequest,
    current_user: dict = Depends(get_current_user),
):
    """새 IRAC 리포트를 PostgreSQL에 저장. 로그인 필수."""
    try:
        service = AnalysisSaveService()
        result_id = service.save_result(request.model_dump())
        return IRACReportSaveResponse(result_id=result_id)
    except Exception as e:
        logger.exception("리포트 저장 실패")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=List[IRACReportListResponse])
def get_list(
    limit: int = 20,
    offset: int = 0,
    current_user: dict = Depends(get_current_user),
):
    """저장된 리포트 목록 조회 — 최신순. 로그인 필수."""
    try:
        service = AnalysisSaveService()
        return service.get_list(limit=limit, offset=offset)
    except Exception as e:
        logger.exception("리포트 목록 조회 실패")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{result_id}", response_model=IRACReportResultResponse)
def get_report(
    result_id: int,
    current_user: dict = Depends(get_current_user),
):
    """result_id로 리포트 단건 조회. 로그인 필수."""
    try:
        service = AnalysisSaveService()
        result = service.get_result(result_id)
        if not result:
            raise HTTPException(status_code=404, detail="리포트를 찾을 수 없습니다.")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("리포트 조회 실패")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{result_id}")
def delete_report(
    result_id: int,
    current_user: dict = Depends(get_current_user),
):
    """result_id로 리포트 삭제. 로그인 필수."""
    try:
        service = AnalysisSaveService()
        result = service.get_result(result_id)
        if not result:
            raise HTTPException(status_code=404, detail="리포트를 찾을 수 없습니다.")
        service.delete_result(result_id)
        return {"message": "삭제 완료", "result_id": result_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("리포트 삭제 실패")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{result_id}/export")
def export_report(
    result_id: int,
    current_user: dict = Depends(get_current_user),
):
    """리포트를 PDF 파일로 내보내기. 로그인 필수."""
    try:
        service = AnalysisSaveService()
        result = service.get_result(result_id)
        if not result:
            raise HTTPException(status_code=404, detail="리포트를 찾을 수 없습니다.")

        # datetime → 문자열 변환 (PDF 생성 시 직렬화 오류 방지)
        if result.get("created_at"):
            result["created_at"] = str(result["created_at"])

        pdf_bytes = generate_irac_pdf(result)

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=irac_report_{result_id}.pdf"
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("PDF 내보내기 실패")
        raise HTTPException(status_code=500, detail=str(e))
