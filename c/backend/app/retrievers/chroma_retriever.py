# Chroma 벡터 검색기
# KoSBERT 임베딩 + Chroma PersistentClient 기반 의미 검색

from __future__ import annotations

import logging
import os
from typing import List

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

COLLECTION_NAME = "precedents"


class ChromaRetriever:
    """Chroma 기반 벡터 유사도 검색기.

    싱글턴 패턴 — 클라이언트/컬렉션/임베딩 모델 최초 1회만 로드.

    컬렉션 스키마 (인덱스 빌드 스크립트 및 TB_CASE_CHUNK 테이블과 반드시 일치):
        documents : 청크 원문 텍스트 (TB_CASE_CHUNK.CHUNK_TEXT)
        metadatas : {
            "case_id"        : str  - TB_CASE.CASE_ID (BIGINT → Chroma는 str만 허용)
            "chunk_type"     : str  - TB_CASE_CHUNK.CHUNK_TYPE ("order"|"claim"|"reason")
            "chunk_index"    : int  - TB_CASE_CHUNK.CHUNK_INDEX
            "embedding_model": str  - TB_CASE_CHUNK.EMBEDDING_MODEL
            "title"          : str  - TB_CASE.CASE_NAME
            "source_type"    : str  - "precedent" | "law"
        }
        ids : "case_{case_id}_chunk_{chunk_index}" (TB_CASE_CHUNK.CHROMA_ID와 동일 포맷)

    거리 메트릭: cosine
        - normalize_embeddings=True 로 생성된 벡터는 내적 = 코사인 유사도
        - Chroma cosine distance = 1 - cosine_similarity
        - score 변환: similarity = 1 - distance (0~1, 높을수록 유사)
    """

    _client            = None
    _collection        = None
    _embedding_service = None

    def __init__(self) -> None:
        os.makedirs(settings.CHROMA_DB_DIR, exist_ok=True)

        if ChromaRetriever._client is None:
            ChromaRetriever._client = chromadb.PersistentClient(
                path=settings.CHROMA_DB_DIR,
                settings=ChromaSettings(anonymized_telemetry=False),
            )

        if ChromaRetriever._collection is None:
            ChromaRetriever._collection = ChromaRetriever._client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )

        if ChromaRetriever._embedding_service is None:
            ChromaRetriever._embedding_service = EmbeddingService()

        self.client            = ChromaRetriever._client
        self.collection        = ChromaRetriever._collection
        self.embedding_service = ChromaRetriever._embedding_service

        logger.info(
            "ChromaRetriever 초기화 완료 — 컬렉션: %s, 문서 수: %d",
            COLLECTION_NAME,
            self.collection.count(),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def search(self, query: str, top_k: int = 5) -> List[dict]:
        """쿼리와 의미적으로 유사한 판례 청크 반환.

        Returns:
            [
                {
                    "case_id"        : 12345,
                    "chunk_type"     : "reason",
                    "chunk_index"    : 2,
                    "title"          : "대법원 ...",
                    "source_type"    : "precedent",
                    "score"          : 0.87,
                    "snippet"        : "...",
                    "embedding_model": "jhgan/ko-sbert-nli",
                }
            ]
        """
        doc_count = self.collection.count()
        if doc_count == 0:
            logger.warning("Chroma 컬렉션이 비어 있습니다. 인덱스 빌드 스크립트를 먼저 실행하세요.")
            return []

        query_embedding = self.embedding_service.embed_text(query)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, doc_count),
            include=["documents", "metadatas", "distances"],
        )

        return self._parse_results(results)

    def add_documents(self, chunks: List[dict]) -> None:
        """판례 청크를 Chroma 컬렉션에 추가 (인덱스 빌드 스크립트에서 호출)."""
        if not chunks:
            return

        ids = [f"case_{c['case_id']}_chunk_{c['chunk_index']}" for c in chunks]
        texts = [c["chunk_text"] for c in chunks]
        metadatas = [
            {
                "case_id":         str(c["case_id"]),
                "chunk_type":      c.get("chunk_type", ""),
                "chunk_index":     c["chunk_index"],
                "embedding_model": settings.EMBEDDING_MODEL_NAME,
                "title":           c.get("title", ""),
                "source_type":     c.get("source_type", "precedent"),
            }
            for c in chunks
        ]

        embeddings = self.embedding_service.embed_texts(texts)
        self.collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        logger.info("Chroma에 %d개 청크 추가 완료", len(chunks))

    def add_precomputed_embeddings(self, chunks: list) -> None:
        """Colab 등 외부에서 이미 임베딩된 청크를 그대로 적재.

        load_chroma_embeddings.py에서 호출.
        embedded_chunks.json 구조:
            [{
                "CASE_ID":        int,
                "CHUNK_TYPE":     str,
                "CHUNK_INDEX":    int,
                "CHUNK_TEXT":     str,
                "embedding":      List[float],
                "EMBEDDING_MODEL": str,
                "CHROMA_ID":      str,
                "title":          str,
                "source_type":    str,
            }]
        """
        if not chunks:
            return

        ids        = [c["CHROMA_ID"] for c in chunks]
        texts      = [c["CHUNK_TEXT"] for c in chunks]
        embeddings = [c["embedding"] for c in chunks]
        metadatas  = [
            {
                "case_id":         str(c["CASE_ID"]),
                "chunk_type":      c.get("CHUNK_TYPE", ""),
                "chunk_index":     c["CHUNK_INDEX"],
                "embedding_model": c.get("EMBEDDING_MODEL", ""),
                "title":           c.get("title", ""),
                "source_type":     c.get("source_type", "precedent"),
            }
            for c in chunks
        ]

        self.collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        logger.info("Colab 임베딩 %d개 청크 적재 완료", len(chunks))

    def count(self) -> int:
        """현재 컬렉션의 총 청크 수 반환."""
        return self.collection.count()

    def get_issue_similarity(self, issue_query: str, case_id: int) -> dict:
        """사용자 핵심 쟁점과 특정 판례 reason 청크의 의미 유사도 계산.

        Returns:
            {"case_id": 486, "similarity": 0.8732, "similarity_percent": 87.3}
        """
        query_embedding = self.embedding_service.embed_text(issue_query)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=1,
            where={
                "$and": [
                    {"case_id": str(case_id)},
                    {"chunk_type": "reason"},
                ]
            },
            include=["metadatas", "distances"],
        )

        distances = results.get("distances", [[]])[0]

        if not distances:
            logger.warning("case_id=%s 의 reason 청크를 Chroma에서 찾지 못했습니다.", case_id)
            return {"case_id": case_id, "similarity": None, "similarity_percent": None}

        similarity = max(0.0, min(1.0, 1.0 - distances[0]))

        return {
            "case_id":            case_id,
            "similarity":         round(similarity, 4),
            "similarity_percent": round(similarity * 100, 1),
        }

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_results(raw: dict) -> List[dict]:
        """Chroma query 결과 → 표준 dict 포맷 변환."""
        parsed    = []
        ids       = raw.get("ids",       [[]])[0]
        documents = raw.get("documents", [[]])[0]
        metadatas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        for i, chroma_id in enumerate(ids):
            meta       = metadatas[i] if i < len(metadatas) else {}
            distance   = distances[i] if i < len(distances) else 1.0
            similarity = max(0.0, 1.0 - distance)

            parsed.append({
                "case_id":         int(meta.get("case_id", 0)),
                "chunk_type":      meta.get("chunk_type", ""),
                "chunk_index":     meta.get("chunk_index", 0),
                "title":           meta.get("title", ""),
                "source_type":     meta.get("source_type", ""),
                "score":           round(similarity, 4),
                "snippet":         documents[i][:300] if i < len(documents) else "",
                "embedding_model": meta.get("embedding_model", ""),
            })

        return parsed

    
    def search_reason_with_embedding(
        self,
        query: str,
        top_k: int = 5,
    ) -> tuple[List[dict], List[float]]:
        """
        reason 청크 의미 검색.

        query embedding을 한 번만 생성하고,
        검색 결과와 함께 반환한다.

        반환된 query_embedding은
        BM25-only 후보의 Chroma 유사도 보충에 재사용한다.
        """

        doc_count = self.collection.count()

        if doc_count == 0:
            logger.warning(
                "Chroma 컬렉션이 비어 있습니다. "
                "인덱스 빌드 스크립트를 먼저 실행하세요."
            )
            return [], []

        # KoSBERT 임베딩은 여기서 딱 한 번
        query_embedding = self.embedding_service.embed_text(query)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, doc_count),
            where={"chunk_type": "reason"},
            include=[
                "documents",
                "metadatas",
                "distances",
            ],
        )

        return (
            self._parse_results(results),
            query_embedding,
        )

    def search_reason(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[dict]:
        """
        기존 search_reason 인터페이스 유지.
        """

        results, _ = self.search_reason_with_embedding(
            query=query,
            top_k=top_k,
        )

        return results

    def get_case_reason_similarity_by_embedding(
        self,
        query_embedding: List[float],
        case_id: int,
    ) -> dict:
        """
        이미 생성된 query embedding을 재사용해서
        특정 판례의 reason 청크와 유사도를 계산한다.

        KoSBERT embed_text()를 다시 호출하지 않는다.
        """

        if not query_embedding:
            return {
                "case_id": case_id,
                "similarity": None,
                "similarity_percent": None,
            }

        where_filter = {
            "$and": [
                {"case_id": str(case_id)},
                {"chunk_type": "reason"},
            ]
        }

        # 해당 판례에 reason 청크가 몇 개 있는지 확인
        case_chunks = self.collection.get(
            where=where_filter,
            include=[],
        )

        chunk_ids = case_chunks.get("ids", [])

        if not chunk_ids:
            logger.warning(
                "case_id=%s 의 reason 청크를 Chroma에서 찾지 못했습니다.",
                case_id,
            )

            return {
                "case_id": case_id,
                "similarity": None,
                "similarity_percent": None,
            }

        # 같은 query_embedding 그대로 사용
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=len(chunk_ids),
            where=where_filter,
            include=[
                "metadatas",
                "distances",
            ],
        )

        distances = results.get(
            "distances",
            [[]],
        )[0]

        if not distances:
            return {
                "case_id": case_id,
                "similarity": None,
                "similarity_percent": None,
            }

        similarities = [
            max(
                0.0,
                min(
                    1.0,
                    1.0 - float(distance),
                ),
            )
            for distance in distances
        ]

        # 해당 판례 reason 청크 평균 유사도
        similarity = (
            sum(similarities)
            / len(similarities)
        )

        return {
            "case_id": case_id,
            "similarity": round(
                similarity,
                4,
            ),
            "similarity_percent": round(
                similarity * 100,
                1,
            ),
        }