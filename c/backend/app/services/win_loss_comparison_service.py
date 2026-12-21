from app.services.precedent_service import PrecedentService
from app.services.retrieval_service import RetrievalService
from app.services.llm_service import LLMService


class WinLossComparisonService:

    def __init__(self):
        self.precedent_service = PrecedentService()
        self.retrieval_service = RetrievalService()
        self.llm_service = LLMService()

    # ==========================================
    # 사용자 사건의 핵심 쟁점 + 상세 사실관계를
    # 판례 검색문으로 구성
    # ==========================================

    def build_issue_query(
        self,
        issue: dict,
        comparison_query: str,
    ) -> str:

        issue_title = (
            issue.get("issue_title")
            or ""
        )

        issue_description = (
            issue.get("issue_description")
            or ""
        )

        query = (
            f"{issue_title} "
            f"{issue_description} "
            f"{comparison_query}"
        ).strip()

        if not query:
            raise ValueError(
                "판례 검색에 사용할 사용자 사건 내용이 없습니다."
            )

        return query

    # ==========================================
    # 사용자 사실 + 핵심 쟁점 기준
    # BM25 + Chroma Top20 검색
    # ==========================================

    def search_similar_cases(
        self,
        issue: dict,
        comparison_query: str,
        top_k: int = 20,
    ) -> list:

        issue_query = self.build_issue_query(
            issue=issue,
            comparison_query=comparison_query,
        )

        # RetrievalService
        # → HybridRetriever
        # → BM25 + Chroma
        results = self.retrieval_service.search_reason_only(
            query=issue_query,
            top_k=top_k + 30,
        )

        filtered_results = []
        seen_case_ids = set()

        for result in results:

            # 판례 데이터만 사용
            if result.get("source_type") != "precedent":
                continue

            result_case_id = int(
                result.get("case_id", 0)
            )

            if not result_case_id:
                continue

            # 같은 판례가 order / claim / reason 등의
            # 여러 청크로 검색될 수 있으므로
            # case_id 기준으로 중복 제거
            if result_case_id in seen_case_ids:
                continue

            seen_case_ids.add(
                result_case_id
            )

            filtered_results.append(
                result
            )

            if len(filtered_results) >= top_k:
                break

        return filtered_results

    # ==========================================
    # 판결 이유에서 핵심 쟁점 관련 문맥 추출
    # ==========================================

    def extract_issue_context(
        self,
        reason_text: str,
        top_issue: dict,
        context_size: int = 8000,
    ) -> str:
        """
        판결 이유 전체에서 현재 핵심 쟁점과
        관련된 부분을 추출한다.

        Top20 후보의 WIN / LOSS / NEUTRAL
        1차 판별에 사용한다.
        """

        if not reason_text:
            return ""

        if len(reason_text) <= context_size:
            return reason_text

        issue_title = (
            top_issue.get("issue_title")
            or ""
        )

        issue_description = (
            top_issue.get("issue_description")
            or ""
        )

        keywords = []

        for source_text in [
            issue_title,
            issue_description,
        ]:
            for word in source_text.split():

                word = (
                    word.strip()
                    .replace(",", "")
                    .replace(".", "")
                    .replace("?", "")
                    .replace("(", "")
                    .replace(")", "")
                )

                if len(word) >= 3:
                    keywords.append(word)

        # 순서를 유지하면서 중복 제거
        keywords = list(
            dict.fromkeys(keywords)
        )

        positions = []

        for keyword in keywords:

            search_start = 0

            while True:

                position = reason_text.find(
                    keyword,
                    search_start,
                )

                if position == -1:
                    break

                positions.append(
                    position
                )

                search_start = (
                    position
                    + len(keyword)
                )

        if positions:

            positions.sort()

            # 쟁점 관련 단어가 등장하는
            # 중앙 위치를 기준으로 문맥 확보
            center = positions[
                len(positions) // 2
            ]

            half = context_size // 2

            start = max(
                0,
                center - half,
            )

            end = min(
                len(reason_text),
                center + half,
            )

            return reason_text[
                start:end
            ]

        # 키워드를 찾지 못한 경우
        # 판결 이유의 앞/뒤 부분 사용
        half = context_size // 2

        return (
            reason_text[:half]
            + "\n\n[중간 부분 생략]\n\n"
            + reason_text[-half:]
        )

    # ==========================================
    # Top20 후보에서
    # WIN 1건 / LOSS 1건 선정
    # ==========================================

    def select_win_loss_precedents(
        self,
        top_issue: dict,
        similar_cases: list,
    ) -> dict:
        """
        유사도 순으로 후보 판례를 확인한다.

        1차:
        쟁점 관련 판결 이유 문맥을 이용해
        WIN / LOSS / NEUTRAL 판별

        2차:
        WIN / LOSS 각각 1건을 확보한 뒤
        선정된 판례만 상세 분석
        """

        win_candidate = None
        loss_candidate = None

        # ==========================================
        # 1차: WIN / LOSS 후보 탐색
        # ==========================================

        for case in similar_cases:

            candidate_case_id = int(
                case.get(
                    "case_id",
                    0,
                )
            )

            if not candidate_case_id:
                continue

            # DB에서 판결 이유 원문 조회
            detail = (
                self.precedent_service
                .get_precedent_for_comparison(
                    case_id=candidate_case_id,
                )
            )

            if detail is None:
                continue

            reason_text = (
                detail.get(
                    "reason_text"
                )
                or ""
            )

            if not reason_text:
                continue

            # 현재 핵심 쟁점 관련 문맥 추출
            issue_context = (
                self.extract_issue_context(
                    reason_text=reason_text,
                    top_issue=top_issue,
                    context_size=8000,
                )
            )

            # 쟁점 인정 / 불인정 판단
            classification = (
                self.llm_service
                .classify_precedent_outcome(
                    top_issue=top_issue,
                    issue_context=issue_context,
                )
            )

            outcome = (
                classification.get(
                    "outcome",
                    "NEUTRAL",
                )
                or "NEUTRAL"
            ).upper()

            # 검색 결과 자체가 유사도 높은 순서이므로
            # 가장 먼저 발견된 WIN / LOSS 사용
            if (
                outcome == "WIN"
                and win_candidate is None
            ):

                win_candidate = {
                    "search_result": case,
                    "detail": detail,
                    "classification": classification,
                }

            elif (
                outcome == "LOSS"
                and loss_candidate is None
            ):

                loss_candidate = {
                    "search_result": case,
                    "detail": detail,
                    "classification": classification,
                }

            # 둘 다 찾으면 탐색 종료
            if (
                win_candidate is not None
                and loss_candidate is not None
            ):
                break

        # ==========================================
        # 2차: 최종 선정된 두 판례만 상세 분석
        # ==========================================

        win_precedent = (
            self._build_selected_precedent(
                candidate=win_candidate,
                top_issue=top_issue,
            )
        )

        loss_precedent = (
            self._build_selected_precedent(
                candidate=loss_candidate,
                top_issue=top_issue,
            )
        )

        return {
            "win_precedent": win_precedent,
            "loss_precedent": loss_precedent,
        }

    # ==========================================
    # 최종 선정 판례 상세 분석
    # ==========================================

    def _build_selected_precedent(
        self,
        candidate: dict | None,
        top_issue: dict,
    ) -> dict | None:

        if candidate is None:
            return None

        case = (
            candidate.get(
                "search_result"
            )
            or {}
        )

        detail = (
            candidate.get(
                "detail"
            )
            or {}
        )

        reason_text = (
            detail.get(
                "reason_text"
            )
            or ""
        )

        analysis = (
            self.llm_service
            .analyze_selected_precedent(
                top_issue=top_issue,
                reason_text=reason_text,
            )
        )

        return {
            "case_id": int(
                case.get(
                    "case_id",
                    0,
                )
            ),

            "case_name": (
                detail.get(
                    "case_name"
                )
                or case.get(
                    "title",
                    "",
                )
            ),

            "case_number": (
                detail.get(
                    "case_number"
                )
            ),

            "court_name": (
                detail.get(
                    "court_name"
                )
            ),

            "decision_date": (
                detail.get(
                    "decision_date"
                )
            ),

            # BM25 + Chroma 검색 결과 점수
            "score": float(
                case.get(
                    "score",
                    0.0,
                )
            ),

            "similarity_percent": (
                float(case["similarity_percent"])
                if case.get("similarity_percent") is not None
                else None
            ),

            "issue_relevant_facts": (
                analysis.get(
                "issue_relevant_facts",
                "",
                )
            ),


            "key_evidence": (
                analysis.get(
                    "key_evidence",
                    "",
                )
            ),

            "legal_principle": (
                analysis.get(
                    "legal_principle",
                    "",
                )
            ),

            "reasoning_structure": (
                analysis.get(
                    "reasoning_structure",
                    "",
                )
            ),

            "judgment_result": (
                analysis.get(
                    "judgment_result",
                    "",
                )
            ),
        }

    # ==========================================
    # 승소·패소 비교 진입점
    # ==========================================

    def prepare_comparison(
        self,
        comparison_query: str,
    ) -> dict:

        # ==========================================
        # 1. 사용자 상세 사건 검증
        # ==========================================

        if (
            not comparison_query
            or not comparison_query.strip()
        ):
            raise ValueError(
                "비교표 생성을 위한 사용자 사건 내용이 없습니다."
            )

        # ==========================================
        # 2. 사용자 상세 사건에서
        # 가장 핵심적인 쟁점 1개 추출
        # ==========================================

        top_issue = (
            self.llm_service
            .extract_comparison_issue(
                comparison_query=comparison_query,
            )
        )

        if not top_issue:
            raise ValueError(
                "사용자 사건에서 핵심 쟁점을 추출할 수 없습니다."
            )

        # ==========================================
        # 3. 검색용 Query 구성
        #
        # 핵심 쟁점 제목
        # +
        # 핵심 쟁점 설명
        # +
        # 사용자의 상세 사건 내용
        # ==========================================

        issue_query = (
            self.build_issue_query(
                issue=top_issue,
                comparison_query=comparison_query,
            )
        )

        # ==========================================
        # 4. 사용자 사실 + 핵심 쟁점 기준
        # BM25 + Chroma 하이브리드 검색
        # ==========================================

        similar_cases = (
            self.search_similar_cases(
                issue=top_issue,
                comparison_query=comparison_query,
                top_k=20,
            )
        )

        if not similar_cases:
            raise ValueError(
                "사용자 사건과 유사한 판례를 찾을 수 없습니다."
            )

        # ==========================================
        # 5. Top20 후보에서
        # WIN / LOSS 판례 선정
        # ==========================================

        comparison = (
            self.select_win_loss_precedents(
                top_issue=top_issue,
                similar_cases=similar_cases,
            )
        )

        # ==========================================
        # 6. 최종 응답
        # ==========================================

        return {
            "top_issue": top_issue,

            "win_precedent": (
                comparison.get(
                    "win_precedent"
                )
            ),

            "loss_precedent": (
                comparison.get(
                    "loss_precedent"
                )
            ),
        }