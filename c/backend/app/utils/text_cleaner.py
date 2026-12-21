# 텍스트 정제 유틸리티
# 여러 공백 제거, 줄바꿈 정리 등 간단한 전처리를 담당한다.

import re


def clean_text(text: str) -> str:
    """기본 문자열 정리"""
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text
