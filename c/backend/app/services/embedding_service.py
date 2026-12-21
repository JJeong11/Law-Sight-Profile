# 임베딩 생성 서비스
# KoSBERT(jhgan/ko-sbert-nli) 기반 한국어 문장 임베딩
# 싱글턴 패턴 — 모델은 서버 실행 중 최초 1회만 로드

from typing import List
from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """KoSBERT 기반 한국어 판례 임베딩 서비스.

    싱글턴 패턴으로 모델을 한 번만 로드하여 메모리 절약 및 성능 향상.
    """

    _model = None   # 클래스 레벨 싱글턴

    def __init__(self):
        if EmbeddingService._model is None:
            logger.info("KoSBERT 모델 최초 로딩 시작: jhgan/ko-sbert-nli")
            EmbeddingService._model = SentenceTransformer("jhgan/ko-sbert-nli")
            logger.info("KoSBERT 모델 로딩 완료")

        self.model = EmbeddingService._model

    def embed_text(self, text: str) -> List[float]:
        """단일 텍스트 → 정규화된 임베딩 벡터."""
        return self.model.encode(text, normalize_embeddings=True).tolist()

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """여러 텍스트 배치 임베딩.

        Args:
            batch_size: CPU 환경 16~32 / GPU 환경 64~128 권장
        """
        return self.model.encode(
            texts,
            normalize_embeddings=True,
            batch_size=batch_size,
            show_progress_bar=len(texts) > 100,
        ).tolist()
