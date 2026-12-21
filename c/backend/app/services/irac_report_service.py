from app.services.llm_service import LLMService


class IRACReportService:

    def __init__(self):
        self.llm_service = LLMService()

    def generate_report(
        self,
        comparison_query: str,
        top_issue: dict,
        win_precedent: dict,
        loss_precedent: dict,
        win_similarity_percent: float | None = None,
        loss_similarity_percent: float | None = None,
    ) -> dict:

        # ==========================================
        # 1. 필수 데이터 검증
        # ==========================================

        if not comparison_query or not comparison_query.strip():
            raise ValueError(
                "사용자 사건 내용이 없습니다."
            )

        if not top_issue:
            raise ValueError(
                "IRAC 분석에 사용할 핵심 쟁점이 없습니다."
            )

        if not win_precedent:
            raise ValueError(
                "인정 판례 ID가 없습니다."
            )

        if not loss_precedent:
            raise ValueError(
                "불인정 판례 ID가 없습니다."
            )

        # 2. 판례 분석값 검증
        required_analysis_fields = [
            "issue_relevant_facts",
            "key_evidence",
            "legal_principle",
            "reasoning_structure",
            "judgment_result",
        ]

        missing_win_fields = [
            field
            for field in required_analysis_fields
            if not win_precedent.get(field)
        ]

        if missing_win_fields:
            raise ValueError(
                "인정 판례 분석 정보가 부족합니다. "
                f"누락 필드: {missing_win_fields}"
            )

        missing_loss_fields = [
            field
            for field in required_analysis_fields
            if not loss_precedent.get(field)
        ]

        if missing_loss_fields:
            raise ValueError(
                "불인정 판례 분석 정보가 부족합니다. "
                f"누락 필드: {missing_loss_fields}"
            )

        # ==========================================
        # 2. 사용자 자연어 → Fact 구조화
        # ==========================================

        case_facts = (
            self.llm_service
            .extract_irac_case_facts(
                case_facts_text=comparison_query,
            )
        )

        # ==========================================
        # 6. 핵심 쟁점 유사도 계산
        # 유사도 계산 X
        # Chroma 호출 X
        # ==========================================

        irac_analysis = (
            self.llm_service
            .generate_final_irac_report(
                case_facts=case_facts,
                top_issue=top_issue,
                win_precedent=win_precedent,
                loss_precedent=loss_precedent,
            )
        ) 
        
        # 5. 응답
        return {
            "win_similarity_percent": (
                win_similarity_percent
                if win_similarity_percent is not None
                else 0.0
            ),
            "loss_similarity_percent": (
                loss_similarity_percent
                if loss_similarity_percent is not None
                else 0.0
            ),
            "facts": case_facts,
            "issue": top_issue,
            "rule": irac_analysis.get("rule") or {},
            "win_precedent": win_precedent,
            "loss_precedent": loss_precedent,
            "application": (
                irac_analysis.get("application") or {}
            ),
            "conclusion": (
                irac_analysis.get("conclusion") or {}
            ),
        }