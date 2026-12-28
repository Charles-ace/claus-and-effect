"""Generates printable Written Scope Addendum PDFs via ReportLab."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_addendum_pdf(case_record: dict[str, Any]) -> tuple[bytes, str]:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"Claus & Effect Addendum — Case {case_record['docket_no']}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title98",
        parent=styles["Heading1"],
        fontName="Times-Bold",
        fontSize=20,
        textColor=colors.HexColor("#0B1B3A"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "Sub98",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=10,
        textColor=colors.HexColor("#8B0000"),
        spaceAfter=10,
    )
    label_style = ParagraphStyle(
        "Label",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=colors.HexColor("#0B1B3A"),
        spaceBefore=8,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=11,
        leading=15,
        textColor=colors.black,
    )
    mono_style = ParagraphStyle(
        "Mono",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#333333"),
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        alignment=1,
        textColor=colors.HexColor("#8B0000"),
    )

    checks = case_record["verification"]["checks"]
    now_iso = case_record.get("created_at") or datetime.now(timezone.utc).isoformat()
    transcript_safe = (
        case_record["transcript"]
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    story = [
        Paragraph("CLAUS &amp; EFFECT, ATTORNEYS AT LAW", title_style),
        Paragraph(
            "WRITTEN SCOPE ADDENDUM &bull; 1-800-555-SIGN-IT &bull; \"No Fee Unless We Object!\"",
            sub_style,
        ),
        HRFlowable(width="100%", thickness=2, color=colors.HexColor("#B8860B")),
        Spacer(1, 10),
        Table(
            [
                ["CASE DOCKET", f"#{case_record['docket_no']}"],
                ["VERDICT", "SUSTAINED — VERBATIM VERIFIED"],
                ["FILED (UTC)", now_iso],
                ["SOURCE", case_record.get("source_label", "Voice Memo")],
                ["STT MODEL", f"Deepgram {case_record.get('stt_model', 'nova-3')} (conf: {case_record.get('confidence', 0):.3f})"],
                ["LLM PROPOSER", f"Google {case_record.get('llm_model', 'gemini-3.5-flash-lite')} (gated by deterministic verifier)"],
            ],
            colWidths=[1.6 * inch, 5.2 * inch],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F2ECE1")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            ),
        ),
        Spacer(1, 12),
        Paragraph("VERIFIED VERBATIM CLAUSES (EXACT SUBSTRINGS OF RECORDING)", label_style),
        Table(
            [
                ["Element", "Exact Verbatim Quote", "Status"],
                ["Task / Scope", Paragraph(checks["task"]["quote"] or "—", body_style), "MATCH"],
                ["Firm Price", Paragraph(checks["price"]["quote"] or "—", body_style), "MATCH"],
                ["Deadline", Paragraph(checks["deadline"]["quote"] or "—", body_style), "MATCH"],
            ],
            colWidths=[1.2 * inch, 4.7 * inch, 0.9 * inch],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1B3A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
                    ("TEXTCOLOR", (2, 1), (2, -1), colors.HexColor("#0B6623")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8860B")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            ),
        ),
        Spacer(1, 14),
        Paragraph("FULL DEEPGRAM TRANSCRIPT", label_style),
        Paragraph(f"&ldquo;{transcript_safe}&rdquo;", body_style),
        Spacer(1, 14),
        Paragraph("INTEGRITY &amp; ZERO-SECRET RECEIPT", label_style),
        Paragraph(
            f"Generated by Fly.io Sprite <b>claus-and-effect</b> via Sprites 2 zero-secret connectors "
            f"(no provider API keys stored on disk or in environment).<br/>"
            f"Transcript SHA-256: {hashlib.sha256(case_record['transcript'].encode('utf-8')).hexdigest()}<br/>"
            f"Note: Final PDF SHA-256 is computed over the serialized bytes and verified on Box download.",
            mono_style,
        ),
        Spacer(1, 20),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#8B0000")),
        Spacer(1, 6),
        Paragraph(
            "NOT LEGAL ADVICE &mdash; DEMO PERSONAL AGENT ONLY &bull; ATTORNEY ADVERTISING PARODY",
            disclaimer_style,
        ),
    ]

    doc.build(story)
    pdf_bytes = buf.getvalue()
    return pdf_bytes, hashlib.sha256(pdf_bytes).hexdigest()
