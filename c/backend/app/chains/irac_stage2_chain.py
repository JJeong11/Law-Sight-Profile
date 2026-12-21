# IRAC 2단계 체인
# 쟁점별 관련 법령/판례 매핑

from typing import Dict, List


class IRACStage2Chain:
    def run(
        self,
        search_query: str,
        issues: list,
        retrieved_docs: list,
    ) -> dict:
        """쟁점과 검색 문서를 매핑.

        issues: llm_service.rank_issues()가 반환한 순위 정렬된 쟁점 목록.
                각 항목에 rank, rank_reason 필드 포함.
        retrieved_docs: HybridRetriever 검색 결과.
        """
        ranked_issues = issues  # 파라미터 → 내부 변수명 연결

        issue_mapping = []

        for issue in ranked_issues:
            issue_mapping.append({
                "issue":             issue.get("issue_title", ""),
                "related_documents": retrieved_docs,
                "rank":              issue.get("rank", 0),
                "rank_reason":       issue.get("rank_reason", ""),
            })

        return {
            "ranked_issues": ranked_issues,
            "primary_issue": ranked_issues[0] if ranked_issues else {},
            "issue_mapping": issue_mapping,
        }
