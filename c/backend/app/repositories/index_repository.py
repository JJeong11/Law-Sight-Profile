# 검색 인덱스 저장소 계층
# BM25 토큰 인덱스, FAISS 인덱스 파일 경로 등을 관리할 수 있다.

from typing import Dict


class IndexRepository:
    def get_index_paths(self) -> Dict[str, str]:
        """인덱스 경로 반환 예시"""
        return {
            "bm25": "app/data/indices/bm25/",
            "faiss": "app/data/indices/faiss/",
        }
