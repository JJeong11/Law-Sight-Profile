# 검색 서비스의 추상화 계층
# BM25, FAISS, Hybrid 검색기를 여기서 묶어 사용할 수 있다.

from typing import List

from app.retrievers.hybrid_retriever import HybridRetriever

class RetrievalService:
    def __init__(self) -> None:
        self.hybrid_retriever = HybridRetriever()

    def retrieve(self, query: str, top_k: int = 5):
        """기본 검색 진입점"""
        return self.hybrid_retriever.search(query=query, top_k=top_k)
    
    def search_reason_only(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[dict]:
        """승소/패소 판례 검색용."""
        return self.hybrid_retriever.search_reason_only(
            query=query,
            top_k=top_k,
        )