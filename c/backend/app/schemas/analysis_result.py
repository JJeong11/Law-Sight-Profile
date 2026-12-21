# IRAC 리포트 저장/조회/내보내기 스키마
# /irac-report 응답 필드 + 사건 설명(comparison_query) 기준

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


# ==========================================
# 저장 요청 — /results/save
# ==========================================

class IssueField(BaseModel):
    """핵심 쟁점 — IRACReportResponse.issue와 동일 구조."""
    issue_title:       str
    issue_description: str
    rank:              int  = 0
    rank_reason:       str  = ""


class FactField(BaseModel):
    summary:          str
    structured_facts: List[str] = Field(default_factory=list)


class RuleField(BaseModel):
    win_precedent_rule:    str
    loss_precedent_rule:   str
    common_legal_standard: str


class ApplicationField(BaseModel):
    win_precedent_comparison:  str
    loss_precedent_comparison: str
    favorable_factors:         List[str] = Field(default_factory=list)
    unfavorable_factors:       List[str] = Field(default_factory=list)
    legal_application:         str


class ConclusionField(BaseModel):
    closer_precedent: str
    expected_result:  str
    reasoning:        str
    strategies:       List[str] = Field(default_factory=list)


class PrecedentField(BaseModel):
    case_id:        int
    case_name:      Optional[str] = None
    case_number:    Optional[str] = None
    court_name:     Optional[str] = None
    decision_date:  Optional[str] = None
    score:               float = 0.0   # 검색 유사도 점수 (승소/패소 비교표에서 전달)
    key_evidence:          str = ""
    legal_principle:       str = ""
    reasoning_structure:   str = ""
    judgment_result:       str = ""


class IRACReportSaveRequest(BaseModel):
    """IRAC 리포트 저장 요청.

    /irac-report 응답 필드 그대로 + 사용자가 처음 입력한 사건 설명.
    """
    comparison_query:        str            # 사용자가 입력한 사건 설명
    win_similarity_percent:  float          # 승소 판례 유사도 %
    loss_similarity_percent: float          # 패소 판례 유사도 %
    facts:                   FactField
    issue:                   IssueField     # 핵심 쟁점 (top_issue → issue로 통일)
    rule:                    RuleField
    application:             ApplicationField
    conclusion:              ConclusionField
    win_precedent:           PrecedentField
    loss_precedent:          PrecedentField
    # 승소 가능성 — 프론트에서 0~100으로 전달, 저장 시 0~1로 변환
    win_probability:         float = 0.0


# ==========================================
# 저장 응답
# ==========================================

class IRACReportSaveResponse(BaseModel):
    result_id: int
    message:   str = "저장 완료"


# ==========================================
# 단건 조회 응답 — /results/{id}
# ==========================================

class IRACReportResultResponse(BaseModel):
    result_id:               int
    comparison_query:        str
    win_similarity_percent:  float
    loss_similarity_percent: float
    facts:                   dict
    issue:                   dict
    rule:                    dict
    application:             dict
    conclusion:              dict
    win_precedent:           dict
    loss_precedent:          dict
    win_probability:         float
    created_at:              datetime


# ==========================================
# 목록 조회 응답 — /results/list
# ==========================================

class IRACReportListResponse(BaseModel):
    result_id:        int
    comparison_query: str
    win_probability:  float
    created_at:       datetime
