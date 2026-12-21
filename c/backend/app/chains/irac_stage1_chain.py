# IRAC 1단계 체인
# 사건 개요 정리 + 핵심 쟁점 추출

from typing import Dict, List
from app.services.llm_service import LLMService

class IRACStage1Chain:

    def __init__(self):
        self.llm_service = LLMService()

    def run(self, case_text: str) -> Dict:
        """
        사건 요약 + 핵심 쟁점 추출
        """

        result = self.llm_service.extract_issues(
            case_text
        )

        return result