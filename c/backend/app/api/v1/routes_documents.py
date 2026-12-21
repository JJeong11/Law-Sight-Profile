# 문서 적재/조회 관련 API 라우터
# 이후 관리자 페이지 또는 배치 스크립트와 연결할 수 있다.

from fastapi import APIRouter, HTTPException

from app.schemas.document import DocumentCreateRequest, DocumentResponse
from app.services.document_service import DocumentService

router = APIRouter()


@router.post("/", response_model=DocumentResponse)
def create_document(request: DocumentCreateRequest) -> DocumentResponse:
    """문서 등록 API"""
    try:
        service = DocumentService()
        created = service.create_document(request.dict())
        return DocumentResponse(**created)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(doc_id: str) -> DocumentResponse:
    """문서 단건 조회 API"""
    try:
        service = DocumentService()
        result = service.get_document(doc_id)
        if not result:
            raise HTTPException(status_code=404, detail="Document not found")
        return DocumentResponse(**result)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
