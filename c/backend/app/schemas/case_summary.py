from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class IssueItem(BaseModel):
    issue_title: str
    issue_description: str
    importance: str = "medium"


class CaseSummaryCreate(BaseModel):
    case_id: int
    overview: Optional[str] = None
    key_issues: List[IssueItem] = Field(default_factory=list)
    court_decision: Optional[str] = None
    model_used: Optional[str] = None


class CaseSummaryResponse(CaseSummaryCreate):
    summary_id: int
    created_at: datetime