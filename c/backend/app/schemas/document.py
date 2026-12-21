# 문서 등록/조회 관련 스키마

from typing import Optional

from pydantic import BaseModel


class DocumentCreateRequest(BaseModel):
    doc_id: str
    title: str
    source_type: str
    content: str
    source_path: Optional[str] = None


class DocumentResponse(BaseModel):
    doc_id: str
    title: str
    source_type: str
    content: str
    source_path: Optional[str] = None
