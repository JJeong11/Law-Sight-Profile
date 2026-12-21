# IRAC 전체 분석 서비스
# Stage1 -> Stage2 -> Stage3 체인을 순차 실행한다.

from typing import Any, Dict, List

from app.chains.irac_stage1_chain import IRACStage1Chain
from app.chains.irac_stage2_chain import IRACStage2Chain
from app.chains.irac_stage3_chain import IRACStage3Chain
from app.services.preprocess_service import PreprocessService
from app.services.retrieval_service import RetrievalService


class IRACService:
    def __init__(self) -> None:
        self.preprocess_service = PreprocessService()
        self.retrieval_service  = RetrievalService()
        self.stage1_chain       = IRACStage1Chain()
        self.stage2_chain       = IRACStage2Chain()
        self.stage3_chain       = IRACStage3Chain()

    def analyze_case(self, case_text: str, top_k: int = 5, use_hybrid: bool = True) -> Dict[str, Any]:
        """사건 분석 전체 흐름"""

        # 1. 입력 텍스트 전처리
        cleaned_text = self.preprocess_service.preprocess_case_text(case_text)

        # 2. Stage1: 사건 요약 및 쟁점 추출
        stage1_result = self.stage1_chain.run(cleaned_text)

        # 3. 관련 문서 검색 (use_hybrid=False 시 검색 건너뜀)
        retrieved_docs = (
            self.retrieval_service.retrieve(query=cleaned_text, top_k=top_k)
            if use_hybrid else []
        )

        # 검색 결과를 법령/판례로 분류 (case_id: int 기준)
        laws: List[dict]       = [d for d in retrieved_docs if d.get("source_type") == "law"]
        precedents: List[dict] = [d for d in retrieved_docs if d.get("source_type") == "precedent"]

        # 4. Stage2: 관련 법률 및 판례 매핑
        stage2_result = self.stage2_chain.run(
            search_query=cleaned_text,           # 쟁점 순위 판단 기준
            issues=stage1_result["issues"],
            retrieved_docs=retrieved_docs,
        )

        # 5. Stage3: 법적 적용 및 결론 도출
        stage3_result = self.stage3_chain.run(
            case_summary=stage1_result["case_summary"],
            issue_mapping=stage2_result["issue_mapping"],
        )

        return {
            "case_summary":         stage1_result["case_summary"],
            "issues":               stage1_result["issues"],
            "retrieved_laws":       laws,
            "retrieved_precedents": precedents,
            "irac_results":         stage3_result["irac_results"],
            "final_summary":        stage3_result["final_summary"],
        }
