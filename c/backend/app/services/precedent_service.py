from app.repositories.precedent_repository import PrecedentRepository
from app.services.llm_service import LLMService

from datetime import datetime


class PrecedentService:

    def __init__(self):
        self.repository = PrecedentRepository()
        self.llm_service = LLMService()

    def extract_issue_context(
        self,
        reason_text: str,
        top_issue: dict,
        context_size: int = 8000,
    ) -> str:
        """
        판결 이유 원문(reason_text)에서
        현재 핵심 쟁점(top_issue)과 관련된 문맥만 추출한다.

        LLM 호출 없이 문자열 기반으로 처리하여
        IRAC 최종 프롬프트의 토큰 수를 줄이는 용도.
        """

        if not reason_text:
            return ""

        issue_title = (
            top_issue.get("issue_title", "")
            or ""
        )

        issue_description = (
            top_issue.get("issue_description", "")
            or ""
        )

        # ==========================================
        # 1. 쟁점 관련 키워드 생성
        # ==========================================

        issue_text = (
            f"{issue_title} {issue_description}"
        ).strip()

        if not issue_text:
            return reason_text[:context_size]

        # 너무 짧거나 의미 없는 단어 제외
        keywords = [
            word.strip()
            for word in issue_text.split()
            if len(word.strip()) >= 2
        ]

        # 중복 제거
        keywords = list(dict.fromkeys(keywords))

        # ==========================================
        # 2. 판결 이유를 문단 단위로 분리
        # ==========================================

        paragraphs = [
            paragraph.strip()
            for paragraph in reason_text.split("\n")
            if paragraph.strip()
        ]

        if not paragraphs:
            return reason_text[:context_size]

        # ==========================================
        # 3. 각 문단에 쟁점 키워드 점수 부여
        # ==========================================

        scored_paragraphs = []

        for index, paragraph in enumerate(paragraphs):

            score = 0

            for keyword in keywords:

                if keyword in paragraph:
                    score += 1

            if score > 0:
                scored_paragraphs.append(
                    (
                        score,
                        index,
                    )
                )

        # ==========================================
        # 4. 관련 문단이 하나도 없으면
        #    원문 앞부분 fallback
        # ==========================================

        if not scored_paragraphs:
            return reason_text[:context_size]

        # ==========================================
        # 5. 점수가 높은 문단부터 선택
        # ==========================================

        scored_paragraphs.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        selected_indexes = set()

        current_length = 0

        for score, index in scored_paragraphs:

            # 해당 문단 앞뒤 문맥도 같이 포함
            candidate_indexes = [
                index - 1,
                index,
                index + 1,
            ]

            for candidate_index in candidate_indexes:

                if (
                    candidate_index < 0
                    or candidate_index >= len(paragraphs)
                ):
                    continue

                if candidate_index in selected_indexes:
                    continue

                paragraph = paragraphs[candidate_index]

                if (
                    current_length
                    + len(paragraph)
                    > context_size
                ):
                    continue

                selected_indexes.add(
                    candidate_index
                )

                current_length += (
                    len(paragraph)
                    + 2
                )

            if current_length >= context_size:
                break

        # ==========================================
        # 6. 원래 판결문 순서대로 재정렬
        # ==========================================

        selected_context = "\n\n".join(
            paragraphs[index]
            for index in sorted(selected_indexes)
        )

        # 혹시 결과가 비어 있으면 fallback
        if not selected_context:
            return reason_text[:context_size]

        return selected_context


    def generate_final_irac_report(
        self,
        case_facts: dict,
        top_issue: dict,
        win_precedent: dict,
        loss_precedent: dict,
    ) -> dict:
        """
        사용자 사건 사실관계와
        이미 선정된 인정/불인정 판례를 이용해
        최종 Rule / Application / Conclusion을 생성한다.

        판례 전체 reason_text를 사용하지 않고
        현재 top_issue와 관련된 문맥만 추출하여
        토큰 사용량과 응답 시간을 줄인다.
        """

        # ==========================================
        # 1. 인정 판례 쟁점 관련 문맥 추출
        # ==========================================

        win_reason_text = (
            win_precedent.get("reason_text")
            or ""
        )

        win_issue_context = (
            self.extract_issue_context(
                reason_text=win_reason_text,
                top_issue=top_issue,
                context_size=8000,
            )
        )

        # ==========================================
        # 2. 불인정 판례 쟁점 관련 문맥 추출
        # ==========================================

        loss_reason_text = (
            loss_precedent.get("reason_text")
            or ""
        )

        loss_issue_context = (
            self.extract_issue_context(
                reason_text=loss_reason_text,
                top_issue=top_issue,
                context_size=8000,
            )
        )

        # ==========================================
        # 3. 최종 IRAC 프롬프트
        # ==========================================

        prompt = f"""
        아래 사용자 사건을 하나의 핵심 법적 쟁점에 대해
        IRAC 방식으로 분석하세요.

        새로운 쟁점을 만들지 마세요.

        제공된 핵심 쟁점이 이 사건의 Issue입니다.

        인정 판례와 불인정 판례는
        이전 단계에서 이미 선정된 판례입니다.

        판례를 다시 검색하거나,
        인정/불인정 여부를 다시 분류하지 마세요.


        ==========================================
        [Fact - 사용자 사건]
        ==========================================

        사건 요약:
        {case_facts.get("summary", "")}

        핵심 사실관계:
        {case_facts.get("structured_facts", [])}


        ==========================================
        [Issue]
        ==========================================

        쟁점 제목:
        {top_issue.get("issue_title", "")}

        쟁점 설명:
        {top_issue.get("issue_description", "")}


        ==========================================
        [인정 판례]
        ==========================================

        사건명:
        {win_precedent.get("case_name", "")}

        사건번호:
        {win_precedent.get("case_number", "")}

        법원:
        {win_precedent.get("court_name", "")}

        현재 Issue 관련 판결 이유:
        {win_issue_context}


        ==========================================
        [불인정 판례]
        ==========================================

        사건명:
        {loss_precedent.get("case_name", "")}

        사건번호:
        {loss_precedent.get("case_number", "")}

        법원:
        {loss_precedent.get("court_name", "")}

        현재 Issue 관련 판결 이유:
        {loss_issue_context}


        ==========================================
        [중요 분석 원칙]
        ==========================================

        인정 판례와 불인정 판례는
        이전 단계에서 이미 현재 Issue를 기준으로
        선정된 판례입니다.

        따라서 다음 작업을 다시 수행하지 마세요.

        - 새로운 판례 검색
        - 인정/불인정 판례 재분류
        - 새로운 핵심 쟁점 생성
        - 새로운 쟁점 순위 계산

        제공된 사용자 Fact와
        제공된 판례 내용에 근거해서만 분석하세요.

        판례에 없는 사실이나 법리를
        임의로 만들어내지 마세요.


        ==========================================
        [1. Rule]
        ==========================================

        인정 판례와 불인정 판례에서
        현재 Issue와 직접 관련된 법리를 추출하여
        판단 기준을 정리하세요.

        반드시 다음을 구분하세요.

        - 인정 판례의 법리
        - 불인정 판례의 법리
        - 두 판례를 종합한 핵심 판단 기준

        제공된 판례에 없는 법률이나 법리를
        임의로 생성하지 마세요.


        ==========================================
        [2. Application]
        ==========================================

        사용자 사건의 Fact를
        인정 판례와 불인정 판례에 각각 비교하세요.


        [인정 판례 비교]

        인정 판례에서
        현재 Issue의 인정에 중요하게 작용한 사실과
        사용자 사건의 사실관계를 비교하세요.

        어떤 사실이 유사하고
        어떤 사실이 다른지 구체적으로 설명하세요.


        [불인정 판례 비교]

        불인정 판례에서
        현재 Issue가 인정되지 않는 데
        중요하게 작용한 사실과
        사용자 사건의 사실관계를 비교하세요.

        어떤 사실이 유사하고
        어떤 사실이 다른지 구체적으로 설명하세요.


        [유리한 요소]

        favorable_factors에는
        현재 Issue에서 사용자의 주장이나 청구가
        인정될 가능성을 높이는 사실만 작성하세요.

        다음과 같은 경우를 포함할 수 있습니다.

        - 인정 판례의 핵심 판단 사실과
          동일하거나 유사한 사실

        - 사용자의 주장을 뒷받침하는
          계약 내용 또는 행위

        - 상대방의 의무 불이행 등을
          뒷받침하는 사실

        단순한 사건 설명이나
        판례와의 차이점은 넣지 마세요.


        [불리한 요소]

        unfavorable_factors에는
        현재 Issue에서 사용자의 주장이나 청구가
        인정될 가능성을 낮추는 사실만 작성하세요.

        다음과 같은 경우를 포함할 수 있습니다.

        - 불인정 판례에서
          청구가 인정되지 않은 핵심 사실과
          유사한 사실

        - 사용자의 주장을 뒷받침할
          증거가 부족한 부분

        - 상대방의 항변을 뒷받침하는 사실

        단순히 판례와 사실관계가 다르다는 이유만으로
        불리한 요소로 판단하지 마세요.

        사용자가 제공하지 않은 사실을
        추측해서 추가하지 마세요.


        [법리 적용]

        사용자 사건의 어떤 Fact가
        인정 판례 또는 불인정 판례의
        핵심 판단 근거와 연결되는지 설명하세요.

        단순히
        "유사하다",
        "다르다"
        라고만 작성하지 마세요.

        어떤 사실 때문에
        어느 판례의 판단 구조에 더 가까운지
        구체적으로 설명하세요.


        ==========================================
        [3. Conclusion]
        ==========================================

        Application 결과를 바탕으로
        다음을 작성하세요.

        - 어느 판례에 더 가까운지
        - 현재 Issue의 예상 판단
        - 예상 판단의 이유
        - 변호사가 준비해야 할 증거 또는 주장
        - 대응 또는 소송 전략

        승소 가능성을 확정적으로 단정하지 마세요.


        반드시 다음 JSON 형식으로만 반환하세요.

        {{
            "rule": {{
                "win_precedent_rule": "...",
                "loss_precedent_rule": "...",
                "common_legal_standard": "..."
            }},

            "application": {{
                "win_precedent_comparison": "...",
                "loss_precedent_comparison": "...",

                "favorable_factors": [
                    "...",
                    "..."
                ],

                "unfavorable_factors": [
                    "...",
                    "..."
                ],

                "legal_application": "..."
            }},

            "conclusion": {{
                "closer_precedent":
                    "인정 판례 | 불인정 판례 | 양쪽 요소 모두 존재",

                "expected_result": "...",

                "reasoning": "...",

                "strategies": [
                    "...",
                    "..."
                ]
            }}
        }}
        """

        # ==========================================
        # 4. 최종 LLM 호출
        # ==========================================

        response = (
            self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "당신은 변호사의 사건 검토를 지원하는 "
                            "한국 법률 분석 AI입니다. "
                            "사용자 사건 사실과 제공된 판례에 "
                            "근거해서만 IRAC 분석을 수행하세요."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=0.1,
                response_format={
                    "type": "json_object"
                },
            )
        )

        content = (
            response.choices[0]
            .message
            .content
        )

        return json.loads(content)

    def get_precedent_for_comparison(
        self,
        case_id: int,
    ) -> dict | None:

        precedent = self.repository.find_detail_by_case_id(
            case_id
        )

        if precedent is None:
            return None

        full_text = (
            precedent.get("full_text")
            or ""
        )

        reason_text = (
            precedent.get("reason_text")
            or ""
        )

        if not full_text and not reason_text:
            return None

        decision_date = precedent.get(
            "decision_date"
        )

        if decision_date:
            decision_date = datetime.strptime(
                decision_date,
                "%Y.%m.%d",
            ).date()

        return {
            "case_id": precedent.get("case_id"),
            "case_name": precedent.get("case_name"),
            "case_number": precedent.get("case_number"),
            "court_name": precedent.get("court_name"),
            "decision_date": decision_date,
            "full_text": full_text,
            "reason_text": reason_text,
        }
    def get_precedent_detail(
        self,
        case_id: int,
        search_query: str,
    ) -> dict | None:
        """판례 상세 조회 — routes_analysis.py에서 호출.

        DB에서 판례 원문을 가져온 뒤 LLM으로 상세 분석 및 쟁점 순위 부여.
        """
        precedent = self.repository.find_detail_by_case_id(case_id)

        if precedent is None:
            return None

        full_text   = precedent.get("full_text")   or ""
        reason_text = precedent.get("reason_text") or ""

        if not full_text and not reason_text:
            return None

        # LLM 상세 분석 + 사용자 검색문 기준 쟁점 순위 부여
        analysis = self.llm_service.analyze_precedent_detail(
            full_text=full_text,
            reason_text=reason_text,
            search_query=search_query,
        )

        from datetime import datetime
        decision_date = precedent.get("decision_date")
        if decision_date and isinstance(decision_date, str):
            try:
                decision_date = datetime.strptime(decision_date, "%Y.%m.%d").date()
            except ValueError:
                decision_date = None

        return {
            "case_id":      precedent.get("case_id"),
            "case_name":    precedent.get("case_name"),
            "case_number":  precedent.get("case_number"),
            "court_name":   precedent.get("court_name"),
            "decision_date": decision_date,
            "result":       precedent.get("result"),
            "judgment": {
                "order":                  analysis.get("order_summary", ""),
                "reason":                 analysis.get("reason_summary", ""),
                "lower_court_decision":   analysis.get("lower_court_decision", ""),
                "supreme_court_decision": analysis.get("supreme_court_decision", ""),
                "conclusion":             analysis.get("conclusion", ""),
            },
            "summary": {
                "overview":     analysis.get("overview", ""),
                "key_issues":   analysis.get("key_issues", []),
                "court_decision": analysis.get("court_decision", ""),
            },
        }
