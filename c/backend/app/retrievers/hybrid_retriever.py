# 하이브리드 검색기
# BM25 + Chroma 결과를 RRF로 결합하여 반환

from typing import List

from app.core.config import settings
from app.retrievers.bm25_retriever import BM25Retriever
from app.retrievers.chroma_retriever import ChromaRetriever
from app.utils.scoring import merge_and_rerank_results


class HybridRetriever:
    def __init__(self) -> None:
        self.bm25_retriever = BM25Retriever()
        self.vector_retriever = ChromaRetriever()

    def search(self, query: str, top_k: int = 5) -> List[dict]:
        """BM25 + Chroma Vector Search 결합 검색 (RRF 방식)

        BM25-only 판례는 query embedding을 재사용해서 유사도 보충.
        """
        fetch_k = top_k * 5

        bm25_results = self.bm25_retriever.search(
            query=query,
            top_k=top_k,
        )

        # query embedding 1회 생성 — Chroma 검색 + BM25-only 보충에 재사용
        vector_results, query_embedding = (
            self.vector_retriever.search_reason_with_embedding(
                query=query,
                top_k=fetch_k,
            )
        )

        hybrid_results = merge_and_rerank_results(
            bm25_results=bm25_results,
            vector_results=vector_results,
            bm25_weight=settings.BM25_WEIGHT,
            vector_weight=settings.VECTOR_WEIGHT,
        )

        final_results = hybrid_results[:top_k]

        # Chroma 결과에서 case_id별 최고 유사도 집계
        chroma_score_by_case = {}
        for r in vector_results:
            cid = int(r.get("case_id", 0) or 0)
            score = r.get("score")
            if cid and score is not None:
                if cid not in chroma_score_by_case or score > chroma_score_by_case[cid]:
                    chroma_score_by_case[cid] = float(score)

        # BM25-only 판례 유사도 보충
        for result in final_results:
            if result.get("similarity_percent") is not None:
                continue  # 이미 유사도 있음

            cid = int(result.get("case_id", 0) or 0)
            if not cid:
                continue

            chroma_score = chroma_score_by_case.get(cid)
            if chroma_score is not None:
                result["similarity_percent"] = round(chroma_score * 100, 1)
                continue

            # Chroma에서 직접 보충
            sim = self.vector_retriever.get_case_reason_similarity_by_embedding(
                query_embedding=query_embedding,
                case_id=cid,
            )
            result["similarity_percent"] = sim.get("similarity_percent")

        return final_results

    def search_reason_only(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[dict]:
        """
        승소/패소 판례 검색용.

        1. BM25 후보 검색
        2. Chroma reason 후보 검색
           - query embedding 1회 생성
        3. BM25 + Chroma RRF 결합
        4. Chroma 결과에 존재하는 판례는 기존 유사도 사용
        5. BM25-only로 RRF 후보에 들어온 판례는
           기존 query embedding을 재사용하여 Chroma 유사도 보충

        따라서 최종 hybrid 후보는 가능한 한
        모두 similarity_percent를 가진다.
        """

        # 후보군을 넉넉하게 확보
        fetch_k = top_k * 5

        # ==========================================
        # 1. BM25 검색
        # ==========================================

        bm25_results = self.bm25_retriever.search(
            query=query,
            top_k=fetch_k,
        )

        # ==========================================
        # 2. Chroma reason 검색
        #
        # query embedding은 여기서 한 번만 생성
        # ==========================================

        (
            vector_results,
            query_embedding,
        ) = self.vector_retriever.search_reason_with_embedding(
            query=query,
            top_k=fetch_k,
        )

        # ==========================================
        # 3. Chroma 검색 결과를
        # case_id 기준 평균 유사도로 집계
        # ==========================================

        chroma_scores_by_case = {}

        for result in vector_results:
            case_id = int(
                result.get(
                    "case_id",
                    0,
                )
                or 0
            )

            if not case_id:
                continue

            score = result.get("score")

            if score is None:
                continue

            chroma_score = float(score)

            chroma_scores_by_case.setdefault(
                case_id,
                [],
            ).append(
                chroma_score
            )

        chroma_score_by_case = {
            case_id: (
                sum(scores)
                / len(scores)
            )
            for case_id, scores in chroma_scores_by_case.items()
            if scores
        }

        # ==========================================
        # 4. BM25 + Chroma RRF
        # ==========================================

        hybrid_results = merge_and_rerank_results(
            bm25_results=bm25_results,
            vector_results=vector_results,
            bm25_weight=settings.BM25_WEIGHT,
            vector_weight=settings.VECTOR_WEIGHT,
        )

        # 실제 반환 후보만 처리하면 됨
        final_results = hybrid_results[:top_k]

        # ==========================================
        # 5. 최종 후보에 Chroma 유사도 붙이기
        # ==========================================

        for result in final_results:
            case_id = int(
                result.get(
                    "case_id",
                    0,
                )
                or 0
            )

            if not case_id:
                continue

            # ------------------------------
            # Chroma 검색 결과에 있었던 판례
            # ------------------------------

            chroma_score = chroma_score_by_case.get(
                case_id
            )

            if chroma_score is not None:
                result["chroma_score"] = round(
                    chroma_score,
                    4,
                )

                result["similarity_percent"] = round(
                    chroma_score * 100,
                    1,
                )

                continue

            # ------------------------------
            # BM25-only 후보
            #
            # query embedding을 새로 만들지 않고
            # 기존 embedding을 그대로 재사용
            # ------------------------------

            similarity_result = (
                self.vector_retriever
                .get_case_reason_similarity_by_embedding(
                    query_embedding=query_embedding,
                    case_id=case_id,
                )
            )

            similarity = similarity_result.get(
                "similarity"
            )

            similarity_percent = similarity_result.get(
                "similarity_percent"
            )

            result["chroma_score"] = similarity
            result["similarity_percent"] = similarity_percent

        return final_results