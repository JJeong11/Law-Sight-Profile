# schemas/glossary.py
# 법률용어 챗봇 요청/응답 스키마

from pydantic import BaseModel, Field


class GlossaryAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500, description="사용자 질문")
    history: list[dict] = Field(
        default_factory=list,
        description="이전 대화 내역 [{role: 'user'|'assistant', content: str}]",
    )


class GlossaryAskResponse(BaseModel):
    is_legal_term: bool = Field(..., description="법률 관련 질문 여부")
    term: str | None = Field(None, description="추출된 핵심 법률 용어")
    definition: str = Field(..., description="설명 (법률 용어면 정의, 아니면 안내 메시지)")
    example: str | None = Field(None, description="쉬운 예시 (법률 용어일 때만)")
