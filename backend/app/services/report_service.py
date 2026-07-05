"""
Report Generation Service
--------------------------
Turns an Analysis DB record into downloadable PDF and DOCX risk assessment
reports.
"""
import json
from pathlib import Path
from docx import Document as DocxDocument
from docx.shared import Pt, RGBColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from app.config import settings

REPORTS_DIR = settings.UPLOAD_DIR.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def _loads(value):
    """Safe JSON loader for fields we stored as JSON strings."""
    if not value:
        return []
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return [value]


def generate_pdf_report(document_filename: str, analysis) -> str:
    output_path = REPORTS_DIR / f"risk_report_{analysis.document_id}.pdf"
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], textColor=colors.HexColor("#1E6B3C"))
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], textColor=colors.HexColor("#1E6B3C"))

    doc = SimpleDocTemplate(str(output_path), pagesize=A4,
                             topMargin=2 * cm, bottomMargin=2 * cm)
    elements = []

    elements.append(Paragraph("AI Contract Risk Assessment Report", title_style))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"<b>Document:</b> {document_filename}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Overall Risk Score:</b> {analysis.risk_score:.0f} / 100", styles["Normal"]))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Executive Summary", heading_style))
    elements.append(Paragraph(analysis.executive_summary or "N/A", styles["Normal"]))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Key Clause Analysis", heading_style))
    clause_rows = [
        ["Contract Type", analysis.contract_type or "N/A"],
        ["Parties Involved", ", ".join(_loads(analysis.parties_involved)) or "N/A"],
        ["Effective Date", analysis.effective_date or "N/A"],
        ["Expiry Date", analysis.expiry_date or "N/A"],
        ["Payment Terms", analysis.payment_terms or "N/A"],
        ["Renewal Clause", analysis.renewal_clause or "N/A"],
        ["Confidentiality Clause", analysis.confidentiality_clause or "N/A"],
        ["Termination Clause", analysis.termination_clause or "N/A"],
    ]
    table = Table(clause_rows, colWidths=[4.5 * cm, 11 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8F3EC")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Risk Findings", heading_style))
    for finding in analysis.risk_findings:
        color = {"low": "#2E7D32", "medium": "#E6A700", "high": "#C62828"}.get(finding.severity.value, "#333")
        elements.append(Paragraph(
            f'<font color="{color}"><b>[{finding.severity.value.upper()}] {finding.category}</b></font>'
            f' (confidence {finding.confidence_score:.0%})',
            styles["Normal"]
        ))
        elements.append(Paragraph(finding.description, styles["Normal"]))
        if finding.explanation:
            elements.append(Paragraph(f"<i>{finding.explanation}</i>", styles["Normal"]))
        elements.append(Spacer(1, 8))

    elements.append(Paragraph("Recommended Actions", heading_style))
    for action in _loads(analysis.recommended_actions):
        elements.append(Paragraph(f"• {action}", styles["Normal"]))

    doc.build(elements)
    return str(output_path)


def generate_docx_report(document_filename: str, analysis) -> str:
    output_path = REPORTS_DIR / f"risk_report_{analysis.document_id}.docx"
    doc = DocxDocument()

    title = doc.add_heading("AI Contract Risk Assessment Report", level=0)
    title.runs[0].font.color.rgb = RGBColor(0x1E, 0x6B, 0x3C)

    doc.add_paragraph(f"Document: {document_filename}")
    doc.add_paragraph(f"Overall Risk Score: {analysis.risk_score:.0f} / 100")

    doc.add_heading("Executive Summary", level=1)
    doc.add_paragraph(analysis.executive_summary or "N/A")

    doc.add_heading("Key Clause Analysis", level=1)
    clause_table = doc.add_table(rows=0, cols=2)
    clause_table.style = "Light Grid Accent 2"
    rows_data = [
        ("Contract Type", analysis.contract_type or "N/A"),
        ("Parties Involved", ", ".join(_loads(analysis.parties_involved)) or "N/A"),
        ("Effective Date", analysis.effective_date or "N/A"),
        ("Expiry Date", analysis.expiry_date or "N/A"),
        ("Payment Terms", analysis.payment_terms or "N/A"),
        ("Renewal Clause", analysis.renewal_clause or "N/A"),
        ("Confidentiality Clause", analysis.confidentiality_clause or "N/A"),
        ("Termination Clause", analysis.termination_clause or "N/A"),
    ]
    for label, value in rows_data:
        row_cells = clause_table.add_row().cells
        row_cells[0].text = label
        row_cells[1].text = str(value)

    doc.add_heading("Risk Findings", level=1)
    for finding in analysis.risk_findings:
        p = doc.add_paragraph()
        run = p.add_run(f"[{finding.severity.value.upper()}] {finding.category} "
                         f"(confidence {finding.confidence_score:.0%})")
        run.bold = True
        doc.add_paragraph(finding.description)
        if finding.explanation:
            doc.add_paragraph(finding.explanation, style="Intense Quote")

    doc.add_heading("Recommended Actions", level=1)
    for action in _loads(analysis.recommended_actions):
        doc.add_paragraph(action, style="List Bullet")

    doc.save(str(output_path))
    return str(output_path)
