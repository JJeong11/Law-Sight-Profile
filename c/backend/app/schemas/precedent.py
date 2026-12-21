from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


# ==========================================
# 판례 상세조회 요청
# ==========================================

class PrecedentDetailRequest(BaseModel):
    case_id: int

    # 유사판례 검색 당시 사용자가 입력했던 검색문
    # 상세분석에서 핵심 쟁점 3개의 관련도 순위를 정할 때 사용
    search_query: str = Field(
        ...,
        description="유사판례 검색 시 사용자가 입력했던 최초 검색문",
    )


# ==========================================
# 판례 핵심 쟁점
# ==========================================

class PrecedentIssue(BaseModel):
    issue_title: str
    issue_description: str

    # 사용자 검색문과의 관련도 순위
    rank: int

    # LLM이 해당 순위로 판단한 이유
    rank_reason: Optional[str] = None


# ==========================================
# 판결문 요약
# ==========================================

class JudgmentSection(BaseModel):
    order: Optional[str] = None
    reason: Optional[str] = None
    lower_court_decision: Optional[str] = None
    supreme_court_decision: Optional[str] = None
    conclusion: Optional[str] = None


# ==========================================
# 판례 요약 카드
# ==========================================

class PrecedentSummary(BaseModel):
    overview: Optional[str] = None

    # rank가 포함된 핵심 쟁점 3개
    key_issues: List[PrecedentIssue] = Field(
        default_factory=list
    )

    court_decision: Optional[str] = None


# ==========================================
# 최종 API Response
# ==========================================

class PrecedentDetailResponse(BaseModel):
    case_id: int

    case_name: Optional[str] = None
    case_number: Optional[str] = None
    court_name: Optional[str] = None
    decision_date: Optional[date] = None

    result: Optional[str] = None

    judgment: JudgmentSection
    summary: PrecedentSummary