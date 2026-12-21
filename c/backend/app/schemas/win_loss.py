from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


# ==========================================
# 승소·패소 비교 요청
# ==========================================

class WinLossComparisonRequest(BaseModel):
    comparison_query: str = Field(
        ...,
        description="비교표 생성을 위해 사용자가 새로 입력한 사건 내용",
    )


# ==========================================
# 비교 기준 쟁점
# ==========================================

class TopIssue(BaseModel):
    issue_title: str
    issue_description: str
    rank: int
    rank_reason: str = ""


# ==========================================
# 최종 선정 판례
# ==========================================

class WinLossPrecedentItem(BaseModel):
    case_id: int

    case_name: Optional[str] = None
    case_number: Optional[str] = None
    court_name: Optional[str] = None
    decision_date: Optional[date] = None

    score: float = 0.0

    # Chroma 의미 유사도 (%)
    similarity_percent: Optional[float] = 0.0

    # 현재 핵심 쟁점과 직접 관련된 사실
    issue_relevant_facts: str = ""

    # 화면 비교표에 표시할 데이터
    key_evidence: str = ""
    legal_principle: str = ""
    reasoning_structure: str = ""
    judgment_result: str = ""


# ==========================================
# 승소·패소 비교 응답
# ==========================================

class WinLossComparisonResponse(BaseModel):
    # 비교 기준이 된 1순위 쟁점
    top_issue: TopIssue


    # 해당 쟁점을 인정한 대표 판례
    win_precedent: Optional[WinLossPrecedentItem] = None

    # 해당 쟁점을 부정한 대표 판례
    loss_precedent: Optional[WinLossPrecedentItem] = None