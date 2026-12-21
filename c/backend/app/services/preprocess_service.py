# 텍스트 전처리 서비스
# 사건 입력 또는 문서 원문에 대한 기본 정제 로직을 담당한다.

from app.utils.text_cleaner import clean_text


class PreprocessService:
    def preprocess_case_text(self, case_text: str) -> str:
        """사건 텍스트 전처리"""
        return clean_text(case_text)

    def preprocess_document_text(self, doc_text: str) -> str:
        """문서 텍스트 전처리"""
        return clean_text(doc_text)
