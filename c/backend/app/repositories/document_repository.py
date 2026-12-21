# 문서 저장소 계층
# 현재는 메모리 기반 예시지만, 이후 SQLite/PostgreSQL로 교체 가능하다.

from typing import Dict, Optional


class DocumentRepository:
    # 간단한 예시를 위해 클래스 변수로 메모리 저장
    _documents: Dict[str, Dict] = {}

    def save(self, document_data: Dict) -> Dict:
        """문서 저장"""
        self._documents[document_data["doc_id"]] = document_data
        return document_data

    def find_by_id(self, doc_id: str) -> Optional[Dict]:
        """ID 기준 문서 조회"""
        return self._documents.get(doc_id)
