
# BM25 검색기
# 실제 구현 시 rank-bm25 또는 Elasticsearch/OpenSearch로 확장 가능

import logging
import os
import pickle
from typing import List

from app.core.config import settings

logger = logging.getLogger(__name__)

# 형태소 분석기 로드 — konlpy 없으면 공백 분리로 자동 fallback
try:
    from konlpy.tag import Okt
    _okt = Okt()

    def _tokenize(text: str) -> List[str]:
        """Okt 형태소 분석기 기반 토크나이징."""
        return _okt.morphs(text, stem=True)   # 어간 추출로 검색 정확도 향상

    logger.info("형태소 분석기(Okt) 로드 완료 — 정확도 향상 모드")

except ImportError:
    def _tokenize(text: str) -> List[str]:
        """konlpy 미설치 시 공백 기준 단순 분리."""
        return text.split()

    logger.warning(
        "konlpy 미설치 — 공백 기준 토크나이징 사용 (정확도 낮음)\n"
        "설치 명령: pip install konlpy"
    )

class BM25Retriever:
    """BM25 키워드 기반 검색기.

    인덱스 구조 (build_bm25_index.py가 생성하는 pickle):
        {
            "bm25":  BM25Okapi 객체,
            "meta":  [
                {
                    "case_id":     int,   # TB_CASE.CASE_ID
                    "chunk_index": int,   # TB_CASE_CHUNK.CHUNK_INDEX
                    "chunk_type":  str,   # "order" | "claim" | "reason"
                    "title":       str,   # TB_CASE.CASE_NAME
                    "source_type": str,   # "precedent"
                    "snippet":     str,   # CHUNK_TEXT 앞 300자
                }
            ]
        }
    """

    def __init__(self) -> None:
        index_path = os.path.join(settings.BM25_INDEX_DIR, "bm25.pkl")
        if not os.path.exists(index_path):
            logger.warning("BM25 인덱스 없음: %s — 빈 결과 반환", index_path)
            self.bm25 = None
            self.corpus_meta = []
            return

        with open(index_path, "rb") as f:
            data = pickle.load(f)

        self.bm25 = data["bm25"]
        self.corpus_meta = data["meta"]
        logger.info("BM25 인덱스 로드 완료 — 청크 수: %d", len(self.corpus_meta))

    def search(self, query: str, top_k: int = 5) -> List[dict]:
        """키워드 기반 검색. 반환 키는 chroma_retriever와 동일하게 맞춤."""
        if self.bm25 is None:
            return []

        tokens = _tokenize(query)  # Okt 형태소 분석기 또는 공백 분리 자동 선택
        scores = self.bm25.get_scores(tokens)

        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True,
        )[:top_k]

        return [
            {
                "case_id":     self.corpus_meta[i]["case_id"],      # int
                "chunk_index": self.corpus_meta[i]["chunk_index"],
                "chunk_type":  self.corpus_meta[i]["chunk_type"],
                "title":       self.corpus_meta[i]["title"],
                "source_type": self.corpus_meta[i]["source_type"],
                "score":       round(float(scores[i]), 4),
                "snippet":     self.corpus_meta[i]["snippet"],
            }
            for i in top_indices
            if scores[i] > 0  # 점수 0인 무관련 결과 제외
        ]

# import logging
# import os
# import pickle
# from typing import List

# from app.core.config import settings

# logger = logging.getLogger(__name__)

# class BM25Retriever:
#     """BM25 키워드 기반 검색기.

#     """

#         """키워드 기반 검색. 반환 키는 chroma_retriever와 동일하게 맞춤."""

