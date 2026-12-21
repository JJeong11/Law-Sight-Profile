# api/v1/routes_glossary.py
# 법률용어 챗봇 라우터

import logging

from fastapi import APIRouter, HTTPException

from app.schemas.glossary import GlossaryAskRequest, GlossaryAskResponse
from app.services.llm_service import LLMService

router = APIRouter()
logger = logging.getLogger(__name__)

_llm_service = LLMService()


@router.post("/ask", response_model=GlossaryAskResponse)
def ask_glossary(request: GlossaryAskRequest) -> GlossaryAskResponse:
    """
    법률 용어 질의응답 엔드포인트.

    - 법률 용어/개념 질문 → 정의 + 예시 반환
    - 법률과 무관한 질문 → is_legal_term=False + 안내 메시지 반환
    - 이전 대화 히스토리(history)를 받아 문맥 기반 응답 가능
    """
    try:
        result = _llm_service.ask_glossary(
            question=request.question,
            history=request.history,
        )
        return GlossaryAskResponse(**result)

    except Exception as e:
        logger.error("glossary ask 처리 중 오류: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="용어 설명 생성 중 오류가 발생했습니다.")
