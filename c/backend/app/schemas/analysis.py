# 분석 요청/응답 스키마 정의
# FastAPI + Pydantic 기반으로 입력값 검증에 사용한다.

from typing import List, Optional
from pydantic import BaseModel, Field


class CaseAnalysisRequest(BaseModel):
    case_text:  str  = Field(...,  description="사건 원문")
    top_k:      int  = Field(5,    description="검색할 문서 수")
    use_hybrid: bool = Field(True, description="하이브리드 검색 사용 여부")


class IssueItem(BaseModel):
    issue_title:       str
    issue_description: str
    importance:        str = "medium"


class RetrievedDocument(BaseModel):
    case_id:            int                    # TB_CASE.CASE_ID (BIGINT)
    chunk_type:         str  = ""             # TB_CASE_CHUNK.CHUNK_TYPE
    chunk_index:        int  = 0              # TB_CASE_CHUNK.CHUNK_INDEX
    title:              str
    source_type:        str
    score:              float                  # RRF 점수
    similarity_percent: Optional[float] = None # 코사인 유사도 % (Chroma만, BM25는 None)
    snippet:            str


class IRACResult(BaseModel):
    issue:       str   # TB_IRAC_REPORT.ISSUE_LIST 항목 — 쟁점목록
    rule:        str   # TB_IRAC_REPORT.RULE_MAPPING — 법률매핑
    application: str   # TB_IRAC_REPORT.APPLICATION_ANALYSIS — 유불리 분석
    conclusion:  str   # TB_IRAC_REPORT.CONCLUSION_SUMMARY — 결론 요약


class Stage1Response(BaseModel):
    """Stage1 단독 테스트/디버그용 응답 스키마."""
    case_summary: str
    issues:       List[IssueItem]


class CaseAnalysisResponse(BaseModel):
    case_summary:         str
    issues:               List[IssueItem]
    retrieved_laws:       List[RetrievedDocument]
    retrieved_precedents: List[RetrievedDocument]
    irac_results:         List[IRACResult]
    final_summary:        str
    win_probability:      float     = 0.0  # TB_IRAC_REPORT.WIN_PROBABILITY
    risk_factors:         List[str] = []   # TB_IRAC_REPORT.RISK_FACTORS
