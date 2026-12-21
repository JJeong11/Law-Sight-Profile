# 문서 청킹 유틸리티
# 긴 판례/법령 문서를 일정 단위로 나누어 검색 품질을 높인다.

from typing import List


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    """간단한 문자 기준 청킹 함수"""
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += max(chunk_size - overlap, 1)

    return chunks
