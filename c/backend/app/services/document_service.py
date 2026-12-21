# 문서 등록/조회 서비스
# 문서 저장소와 직접 통신하는 계층

from typing import Dict, Optional

from app.repositories.document_repository import DocumentRepository


class DocumentService:
    def __init__(self) -> None:
        self.repository = DocumentRepository()

    def create_document(self, document_data: Dict) -> Dict:
        """문서 저장"""
        return self.repository.save(document_data)

    def get_document(self, doc_id: str) -> Optional[Dict]:
        """문서 단건 조회"""
        return self.repository.find_by_id(doc_id)
