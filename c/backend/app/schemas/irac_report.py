from typing import List, Optional

from pydantic import BaseModel, Field

# 핵심 쟁점
class TopIssueRequest(BaseModel):
    issue_title: str
    issue_description: str
    rank: int = 1
    rank_reason: str = ""


# 판례 정보
# 승소·패소 비교 결과 → IRAC 요청에서 재사용

class IRACPrecedentInfo(BaseModel):
    case_id: int

    case_name: Optional[str] = None
    case_number: Optional[str] = None
    court_name: Optional[str] = None
    decision_date: Optional[str] = None

    # Chroma 검색 유사도 점수
    score: float = 0.0

    issue_relevant_facts: str = ""
    key_evidence: str = ""
    legal_principle: str = ""
    reasoning_structure: str = ""
    judgment_result: str = ""

# ==========================================
# IRAC 요청
# ==========================================

class IRACReportRequest(BaseModel):
    # 최초 판례 검색문
    comparison_query: str

    top_issue: TopIssueRequest

    # 승소·패소 비교 단계에서 선정된 판례 ID
    win_precedent: IRACPrecedentInfo
    loss_precedent: IRACPrecedentInfo

    win_similarity_percent: Optional[float] = None
    loss_similarity_percent: Optional[float] = None


# ==========================================
# Fact
# ==========================================

class FactSection(BaseModel):
    summary: str
    structured_facts: List[str]


# ==========================================
# Rule
# ==========================================

class RuleSection(BaseModel):
    win_precedent_rule: str
    loss_precedent_rule: str
    common_legal_standard: str


# ==========================================
# Application
# ==========================================

class ApplicationSection(BaseModel):

    win_precedent_comparison: str
    loss_precedent_comparison: str

    favorable_factors: List[str] = Field(
        default_factory=list
    )

    unfavorable_factors: List[str] = Field(
        default_factory=list
    )

    legal_application: str


# ==========================================
# Conclusion
# ==========================================

class ConclusionSection(BaseModel):

    closer_precedent: str
    expected_result: str
    reasoning: str

    strategies: List[str] = Field(
        default_factory=list
    )


# ==========================================
# IRAC 최종 응답
# ==========================================

class IRACReportResponse(BaseModel):

    win_similarity_percent: float = 0.0
    loss_similarity_percent: float = 0.0

    facts: FactSection

    # 앞 단계에서 확정된 핵심 쟁점
    issue: TopIssueRequest

    rule: RuleSection

    win_precedent: IRACPrecedentInfo
    loss_precedent: IRACPrecedentInfo

    application: ApplicationSection

    conclusion: ConclusionSection