# IRAC 리포트 PDF 생성 서비스
# reportlab 기반 — 한글 폰트는 나눔고딕 사용

import io
import logging
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)

# 한글 폰트 등록 — NanumGothic (서버에 없으면 DejaVuSans fallback)
_FONT_NAME = "NanumGothic"
_FONT_BOLD  = "NanumGothicBold"

def _register_fonts():
    import os
    font_paths = [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/nanum/NanumGothic.ttf",
        "/usr/local/share/fonts/NanumGothic.ttf",
    ]
    bold_paths = [
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        "/usr/share/fonts/nanum/NanumGothicBold.ttf",
        "/usr/local/share/fonts/NanumGothicBold.ttf",
    ]

    for path in font_paths:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont(_FONT_NAME, path))
            break
    else:
        pdfmetrics.registerFont(TTFont(_FONT_NAME, "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))

    for path in bold_paths:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont(_FONT_BOLD, path))
            break
    else:
        pdfmetrics.registerFont(TTFont(_FONT_BOLD, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))

_register_fonts()


def _styles():
    """PDF 스타일 정의."""
    return {
        "title": ParagraphStyle(
            "title", fontName=_FONT_BOLD, fontSize=18,
            textColor=colors.HexColor("#1a1a2e"), spaceAfter=6,
        ),
        "section": ParagraphStyle(
            "section", fontName=_FONT_BOLD, fontSize=13,
            textColor=colors.HexColor("#16213e"),
            spaceBefore=14, spaceAfter=4,
        ),
        "subsection": ParagraphStyle(
            "subsection", fontName=_FONT_BOLD, fontSize=11,
            textColor=colors.HexColor("#0f3460"),
            spaceBefore=8, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "body", fontName=_FONT_NAME, fontSize=10,
            leading=16, spaceAfter=4,
        ),
        "label": ParagraphStyle(
            "label", fontName=_FONT_BOLD, fontSize=10,
            textColor=colors.HexColor("#555555"), spaceAfter=2,
        ),
        "small": ParagraphStyle(
            "small", fontName=_FONT_NAME, fontSize=9,
            textColor=colors.HexColor("#666666"), leading=14,
        ),
        "badge_win": ParagraphStyle(
            "badge_win", fontName=_FONT_BOLD, fontSize=10,
            textColor=colors.HexColor("#155724"),
        ),
        "badge_loss": ParagraphStyle(
            "badge_loss", fontName=_FONT_BOLD, fontSize=10,
            textColor=colors.HexColor("#721c24"),
        ),
    }


def _safe(text) -> str:
    """None 또는 비문자열 → 빈 문자열."""
    if text is None:
        return ""
    return str(text).replace("<", "&lt;").replace(">", "&gt;")


def _hr(story):
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 4))


def _bullet_list(items: list, style) -> list:
    """리스트 항목 → Paragraph 리스트."""
    return [Paragraph(f"• {_safe(item)}", style) for item in (items or [])]


def generate_irac_pdf(report: dict) -> bytes:
    """IRAC 리포트 dict → PDF bytes 반환.

    Args:
        report: DB에서 조회한 irac_report_results 레코드 (dict)

    Returns:
        PDF 바이너리 (bytes)
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=20 * mm, bottomMargin=20 * mm,
    )

    s = _styles()
    story = []

    # ==========================================
    # 표지
    # ==========================================
    story.append(Spacer(1, 20))
    story.append(Paragraph("LAW-SIGHT IRAC 전략 리포트", s["title"]))
    _hr(story)

    # 사건 설명
    story.append(Paragraph("사건 설명", s["label"]))
    story.append(Paragraph(_safe(report.get("comparison_query")), s["body"]))
    story.append(Spacer(1, 8))

    # 유사도
    win_sim  = report.get("win_similarity_percent",  0.0)
    loss_sim = report.get("loss_similarity_percent", 0.0)
    sim_data = [
        [Paragraph("구분", s["label"]),
         Paragraph("유사도", s["label"])],
        [Paragraph("승소 판례", s["badge_win"]),
         Paragraph(f"{win_sim:.1f}%", s["badge_win"])],
        [Paragraph("패소 판례", s["badge_loss"]),
         Paragraph(f"{loss_sim:.1f}%", s["badge_loss"])],
    ]
    sim_table = Table(sim_data, colWidths=[60 * mm, 40 * mm])
    sim_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(sim_table)
    story.append(Spacer(1, 12))

    # ==========================================
    # 1. 핵심 쟁점
    # ==========================================
    issue = report.get("issue") or {}
    story.append(Paragraph("1. 핵심 쟁점", s["section"]))
    story.append(Paragraph(_safe(issue.get("issue_title")), s["subsection"]))
    story.append(Paragraph(_safe(issue.get("issue_description")), s["body"]))
    if issue.get("rank_reason"):
        story.append(Paragraph(f"선정 이유: {_safe(issue.get('rank_reason'))}", s["small"]))
    _hr(story)

    # ==========================================
    # 2. 사실관계
    # ==========================================
    facts = report.get("facts") or {}
    story.append(Paragraph("2. 사실관계", s["section"]))
    story.append(Paragraph(_safe(facts.get("summary")), s["body"]))
    for item in _bullet_list(facts.get("structured_facts", []), s["body"]):
        story.append(item)
    _hr(story)

    # ==========================================
    # 3. 관련 법령 (Rule)
    # ==========================================
    rule = report.get("rule") or {}
    story.append(Paragraph("3. 관련 법령", s["section"]))
    story.append(Paragraph("공통 법리", s["subsection"]))
    story.append(Paragraph(_safe(rule.get("common_legal_standard")), s["body"]))
    story.append(Paragraph("승소 판례 법리", s["subsection"]))
    story.append(Paragraph(_safe(rule.get("win_precedent_rule")), s["body"]))
    story.append(Paragraph("패소 판례 법리", s["subsection"]))
    story.append(Paragraph(_safe(rule.get("loss_precedent_rule")), s["body"]))
    _hr(story)

    # ==========================================
    # 4. 판례 비교
    # ==========================================
    win  = report.get("win_precedent")  or {}
    loss = report.get("loss_precedent") or {}

    story.append(Paragraph("4. 판례 비교", s["section"]))

    compare_data = [
        [Paragraph("항목", s["label"]),
         Paragraph("✅ 승소 판례", s["badge_win"]),
         Paragraph("❌ 패소 판례", s["badge_loss"])],
        [Paragraph("판례명", s["label"]),
         Paragraph(_safe(win.get("case_name")),  s["small"]),
         Paragraph(_safe(loss.get("case_name")), s["small"])],
        [Paragraph("사건번호", s["label"]),
         Paragraph(_safe(win.get("case_number")),  s["body"]),
         Paragraph(_safe(loss.get("case_number")), s["body"])],
        [Paragraph("법원", s["label"]),
         Paragraph(_safe(win.get("court_name")),  s["body"]),
         Paragraph(_safe(loss.get("court_name")), s["body"])],
        [Paragraph("판결일", s["label"]),
         Paragraph(_safe(win.get("decision_date")),  s["body"]),
         Paragraph(_safe(loss.get("decision_date")), s["body"])],
        [Paragraph("판결 결과", s["label"]),
         Paragraph(_safe(win.get("judgment_result")),  s["body"]),
         Paragraph(_safe(loss.get("judgment_result")), s["body"])],
    ]
    col_w = [30 * mm, 75 * mm, 75 * mm]
    compare_table = Table(compare_data, colWidths=col_w)
    compare_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(compare_table)
    story.append(Spacer(1, 8))

    # 핵심 증거
    story.append(Paragraph("핵심 증거 및 법적 원칙", s["subsection"]))
    ev_data = [
        [Paragraph("구분", s["label"]),
         Paragraph("✅ 승소 판례", s["badge_win"]),
         Paragraph("❌ 패소 판례", s["badge_loss"])],
        [Paragraph("핵심 증거", s["label"]),
         Paragraph(_safe(win.get("key_evidence")),  s["small"]),
         Paragraph(_safe(loss.get("key_evidence")), s["small"])],
        [Paragraph("법적 원칙", s["label"]),
         Paragraph(_safe(win.get("legal_principle")),  s["small"]),
         Paragraph(_safe(loss.get("legal_principle")), s["small"])],
    ]
    ev_table = Table(ev_data, colWidths=col_w)
    ev_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(ev_table)
    _hr(story)

    # ==========================================
    # 5. 법적 적용 (Application)
    # ==========================================
    app = report.get("application") or {}
    story.append(Paragraph("5. 법적 적용", s["section"]))

    story.append(Paragraph("승소 판례와의 비교", s["subsection"]))
    story.append(Paragraph(_safe(app.get("win_precedent_comparison")), s["body"]))

    story.append(Paragraph("패소 판례와의 비교", s["subsection"]))
    story.append(Paragraph(_safe(app.get("loss_precedent_comparison")), s["body"]))

    story.append(Paragraph("유리한 요소", s["subsection"]))
    for item in _bullet_list(app.get("favorable_factors", []), s["body"]):
        story.append(item)

    story.append(Paragraph("불리한 요소", s["subsection"]))
    for item in _bullet_list(app.get("unfavorable_factors", []), s["body"]):
        story.append(item)

    story.append(Paragraph("법적 적용 결론", s["subsection"]))
    story.append(Paragraph(_safe(app.get("legal_application")), s["body"]))
    _hr(story)

    # ==========================================
    # 6. 결론 및 전략 (Conclusion)
    # ==========================================
    conclusion = report.get("conclusion") or {}
    story.append(Paragraph("6. 결론 및 전략", s["section"]))

    story.append(Paragraph("유사 판례", s["label"]))
    story.append(Paragraph(_safe(conclusion.get("closer_precedent")), s["body"]))

    story.append(Paragraph("예상 결과", s["subsection"]))
    story.append(Paragraph(_safe(conclusion.get("expected_result")), s["body"]))

    story.append(Paragraph("근거", s["subsection"]))
    story.append(Paragraph(_safe(conclusion.get("reasoning")), s["body"]))

    story.append(Paragraph("권장 전략", s["subsection"]))
    for item in _bullet_list(conclusion.get("strategies", []), s["body"]):
        story.append(item)

    # ==========================================
    # 빌드
    # ==========================================
    doc.build(story)
    return buffer.getvalue()
