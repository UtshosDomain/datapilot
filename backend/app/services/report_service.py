"""Report service for generating reports from analyses (Phase 8).

The report pipeline is:

1. ``_generate_html`` renders an analysis into a self-contained business
   document (executive summary, key findings, recommendations, validation,
   methodology/SQL, results table).
2. ``generate_pdf_from_html`` parses that exact HTML back into ReportLab
   flowables — no external HTML-to-PDF engine needed. If reportlab is not
   installed it returns ``None`` so callers degrade gracefully.
3. Both artifacts are persisted on the ``reports`` row (``html_content``,
   ``pdf_content``) at create time; the API can regenerate the PDF lazily
   later via ``store_pdf``.

Ownership notes: every lookup coerces incoming IDs with
:func:`app.utils.ids.coerce_uuid` (SQLAlchemy's Uuid bind processor rejects
raw strings on some backends) and compares owners as strings, because JWT
subjects arrive as ``str`` while ORM columns expose ``uuid.UUID``.
"""
import html as html_lib
import re
from datetime import datetime
from io import BytesIO
from typing import Optional
from sqlalchemy.orm import Session

from app.models.report import Report
from app.models.analysis import Analysis
from app.utils.ids import coerce_uuid


class ReportService:
    """Service for report generation and management"""

    @staticmethod
    def create_report(
        db: Session,
        user_id: str,
        analysis_id: str,
        title: str,
        description: Optional[str] = None,
    ) -> Report:
        """Create a report from an analysis"""
        try:
            analysis_uuid = coerce_uuid(analysis_id)
        except ValueError:
            raise ValueError("Analysis not found or access denied")

        analysis = (
            db.query(Analysis).filter(Analysis.id == analysis_uuid).first()
        )
        if not analysis or str(analysis.user_id) != str(user_id):
            raise ValueError("Analysis not found or access denied")

        # Generate HTML content from analysis
        html_content = ReportService._generate_html(analysis)

        # Best-effort PDF generation. We don't fail report creation if PDF
        # generation is unavailable (e.g. reportlab not installed).
        pdf_bytes = ReportService.generate_pdf_from_html(html_content)

        # Create report record
        report = Report(
            user_id=coerce_uuid(user_id),
            analysis_id=analysis_uuid,
            title=title,
            description=description,
            html_content=html_content,
            pdf_content=pdf_bytes,
        )

        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    # ------------------------------------------------------------------
    # HTML rendering
    # ------------------------------------------------------------------

    @staticmethod
    def _generate_html(analysis: Analysis) -> str:
        """Generate HTML content from analysis data."""
        question = html_lib.escape(analysis.question or "Analysis")
        sql_query = html_lib.escape(analysis.sql_query or "")
        result_json = analysis.result_json or {}

        summary_text = getattr(analysis, "summary_text", None)
        findings = list(getattr(analysis, "findings", None) or [])
        recommendations = list(getattr(analysis, "recommendations", None) or [])
        validation_status = getattr(analysis, "validation_status", None)
        validation_json = getattr(analysis, "validation_json", None) or {}

        e = html_lib.escape  # shorthand

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{question}</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 900px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                h1 {{
                    color: #1f2937;
                    border-bottom: 3px solid #3b82f6;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #374151;
                    margin-top: 30px;
                }}
                .metadata {{
                    background-color: #f3f4f6;
                    padding: 15px;
                    border-radius: 8px;
                    margin-bottom: 20px;
                }}
                .metadata p {{
                    margin: 5px 0;
                    font-size: 14px;
                }}
                .section {{
                    margin-bottom: 30px;
                }}
                .validation-valid {{ color: #047857; font-weight: bold; }}
                .validation-needs_revision {{ color: #b45309; font-weight: bold; }}
                .validation-uncertain {{ color: #b45309; font-weight: bold; }}
                ul {{
                    padding-left: 22px;
                }}
                li {{
                    margin-bottom: 6px;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 20px;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 12px;
                    text-align: left;
                }}
                th {{
                    background-color: #f3f4f6;
                    font-weight: bold;
                }}
                tr:nth-child(even) {{
                    background-color: #f9fafb;
                }}
                .code-block {{
                    background-color: #1f2937;
                    color: #10b981;
                    padding: 15px;
                    border-radius: 8px;
                    overflow-x: auto;
                    font-family: 'Courier New', monospace;
                    font-size: 12px;
                }}
                .footer {{
                    border-top: 1px solid #e5e7eb;
                    margin-top: 40px;
                    padding-top: 20px;
                    font-size: 12px;
                    color: #6b7280;
                }}
            </style>
        </head>
        <body>
            <h1>{question}</h1>
            <div class="metadata">
                <p><strong>Generated:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>Status:</strong> {e((analysis.status or '').upper())}</p>
            </div>
        """

        # Executive Summary (Phase 6 structured response)
        if summary_text:
            html += f"""
            <div class="section">
                <h2>Executive Summary</h2>
                <p>{e(summary_text)}</p>
            </div>
            """

        # Key Findings
        if findings:
            items = "".join(f"<li>{e(f)}</li>" for f in findings)
            html += f"""
            <div class="section">
                <h2>Key Findings</h2>
                <ul>{items}</ul>
            </div>
            """

        # Recommendations
        if recommendations:
            items = "".join(f"<li>{e(r)}</li>" for r in recommendations)
            html += f"""
            <div class="section">
                <h2>Recommended Follow-ups</h2>
                <ul>{items}</ul>
            </div>
            """

        # Validation verdict (Phase 6 validator output)
        if validation_status:
            confidence = validation_json.get("confidence_level")
            concerns = list(validation_json.get("concerns") or [])
            conf_html = ""
            if isinstance(confidence, (int, float)):
                conf_html = (
                    f"<p><strong>Confidence:</strong> "
                    f"{round(float(confidence) * 100)}%</p>"
                )
            concerns_items = "".join(f"<li>{e(c)}</li>" for c in concerns)
            concerns_html = (
                f"<ul>{concerns_items}</ul>" if concerns else ""
            )
            html += f"""
            <div class="section">
                <h2>Validation</h2>
                <p class="validation-{e(validation_status)}"><strong>Status:</strong> {e(validation_status.replace('_', ' ').upper())}</p>
                {conf_html}
                {concerns_html}
            </div>
            """

        # Methodology: the generated SQL query
        if sql_query:
            html += f"""
            <div class="section">
                <h2>Methodology</h2>
                <div class="code-block">
            """ + sql_query + """
                </div>
            </div>
            """

        # Results table
        columns = result_json.get("columns", []) if isinstance(result_json, dict) else []
        rows = result_json.get("rows", []) if isinstance(result_json, dict) else []
        if rows:
            header_cells = "".join(f"<th>{e(str(c))}</th>" for c in columns)
            body_rows = []
            for row in rows[:100]:  # Limit to 100 rows
                cells = "".join(
                    f"<td>{e(str(row.get(c, '—')))}</td>" for c in columns
                )
                body_rows.append(f"<tr>{cells}</tr>")
            html += f"""
            <div class="section">
                <h2>Results</h2>
                <table>
                    <thead>
                        <tr>{header_cells}</tr>
                    </thead>
                    <tbody>
                        {''.join(body_rows)}
                    </tbody>
                </table>
                <p><em>{len(rows)} rows total</em></p>
            </div>
            """

        # Footer
        html += """
            <div class="footer">
                <p>Generated by DataPilot | AI-Powered Data Analytics</p>
            </div>
        </body>
        </html>
        """
        return html

    # ------------------------------------------------------------------
    # Reads / deletes
    # ------------------------------------------------------------------

    @staticmethod
    def get_report(db: Session, report_id: str) -> Optional[Report]:
        """Get a report by ID (None for malformed IDs)."""
        try:
            report_uuid = coerce_uuid(report_id)
        except ValueError:
            return None
        return db.query(Report).filter(Report.id == report_uuid).first()

    @staticmethod
    def list_reports(
        db: Session, user_id: str, limit: int = 50, offset: int = 0
    ) -> list[Report]:
        """List all reports for a user (paginated, newest first)."""
        try:
            user_uuid = coerce_uuid(user_id)
        except ValueError:
            return []
        return (
            db.query(Report)
            .filter(Report.user_id == user_uuid)
            .order_by(Report.created_at.desc())
            .offset(max(offset, 0))
            .limit(min(max(limit, 1), 200))
            .all()
        )

    @staticmethod
    def delete_report(db: Session, report_id: str, user_id: str) -> bool:
        """Delete a report (if user is owner)"""
        report = ReportService.get_report(db, report_id)
        if not report or str(report.user_id) != str(user_id):
            return False

        db.delete(report)
        db.commit()
        return True

    @staticmethod
    def store_pdf(db: Session, report_id: str, user_id: str, pdf_bytes: bytes) -> bool:
        """Persist generated PDF bytes onto an existing report."""
        report = ReportService.get_report(db, report_id)
        if not report or str(report.user_id) != str(user_id):
            return False
        report.pdf_content = pdf_bytes
        db.commit()
        return True

    # ------------------------------------------------------------------
    # PDF rendering
    # ------------------------------------------------------------------

    @staticmethod
    def generate_pdf_from_html(html_content: str) -> Optional[bytes]:
        """
        Generate a PDF from the report's HTML content using ReportLab.

        The renderer parses the simple HTML produced by ``_generate_html`` and
        reproduces the same sections (title, metadata, executive summary,
        findings, recommendations, validation, SQL, results table, footer)
        without needing a full HTML-to-PDF engine. If reportlab is not
        installed, returns ``None`` so callers can degrade gracefully.
        """
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import LETTER
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.lib.units import inch
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ImportError:
            return None

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=LETTER,
            leftMargin=0.75 * inch,
            rightMargin=0.75 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
            title="DataPilot Report",
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "Title",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#1f2937"),
            spaceAfter=6,
        )
        meta_style = ParagraphStyle(
            "Meta",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#374151"),
            leading=13,
        )
        body_style = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontSize=10,
            leading=15,
        )
        h2_style = ParagraphStyle(
            "H2",
            parent=styles["Heading2"],
            fontSize=13,
            textColor=colors.HexColor("#1f2937"),
            spaceBefore=12,
            spaceAfter=6,
        )
        bullet_style = ParagraphStyle(
            "Bullet",
            parent=body_style,
            leftIndent=14,
            bulletIndent=4,
            spaceAfter=3,
        )
        code_style = ParagraphStyle(
            "Code",
            parent=styles["Code"],
            fontName="Courier",
            fontSize=9,
            textColor=colors.HexColor("#10b981"),
            backColor=colors.HexColor("#1f2937"),
            leading=12,
            leftIndent=4,
            rightIndent=4,
            spaceBefore=4,
            spaceAfter=8,
        )
        footer_style = ParagraphStyle(
            "Footer",
            parent=styles["Normal"],
            fontSize=8,
            textColor=colors.HexColor("#6b7280"),
            alignment=1,  # center
        )

        story = []

        # --- Title (from <h1>...</h1>) ---
        title = _extract_tag_text(html_content, "h1") or "Analysis Report"
        story.append(Paragraph(html_lib.escape(title), title_style))

        # --- Metadata block ---
        meta_lines = _extract_div_paragraphs(html_content, "metadata")
        for line in meta_lines:
            story.append(Paragraph(line, meta_style))
        if meta_lines:
            story.append(Spacer(1, 10))

        # --- Executive Summary ---
        summary_block = _extract_section(html_content, "Executive Summary")
        if summary_block:
            story.append(Paragraph("Executive Summary", h2_style))
            text = _strip_heading(summary_block, "Executive Summary").strip()
            if text:
                story.append(Paragraph(html_lib.escape(text), body_style))

        # --- Key Findings ---
        findings_block = _extract_section(html_content, "Key Findings")
        if findings_block:
            story.append(Paragraph("Key Findings", h2_style))
            for item in _extract_list_items(findings_block):
                story.append(Paragraph(item, bullet_style, bulletText="•"))

        # --- Recommended Follow-ups ---
        recs_block = _extract_section(html_content, "Recommended Follow-ups")
        if recs_block:
            story.append(Paragraph("Recommended Follow-ups", h2_style))
            for item in _extract_list_items(recs_block):
                story.append(Paragraph(item, bullet_style, bulletText="•"))

        # --- Validation ---
        validation_block = _extract_section(html_content, "Validation")
        if validation_block:
            story.append(Paragraph("Validation", h2_style))
            for line in _extract_paragraph_texts(validation_block):
                story.append(Paragraph(line, meta_style))
            for item in _extract_list_items(validation_block):
                story.append(Paragraph(item, bullet_style, bulletText="•"))

        # --- Generated SQL ---
        sql_block = _extract_block(html_content, "code-block")
        if sql_block:
            story.append(Paragraph("Generated SQL Query", h2_style))
            sql_text = html_lib.escape(_strip_tags(sql_block).strip())
            story.append(Paragraph(sql_text.replace("\n", "<br/>"), code_style))

        # --- Results table ---
        results_block = _extract_section(html_content, "Results")
        if results_block and "<table" in results_block:
            story.append(Paragraph("Results", h2_style))
            headers = re.findall(r"<th>(.*?)</th>", results_block, flags=re.DOTALL)
            rows_html = re.findall(r"<tr>(.*?)</tr>", results_block, flags=re.DOTALL)
            data = []
            if headers:
                data.append([html_lib.escape(_strip_tags(h).strip()) for h in headers])
            for tr in rows_html:
                cells = re.findall(r"<td>(.*?)</td>", tr, flags=re.DOTALL)
                if not cells:
                    continue
                data.append([html_lib.escape(_strip_tags(c).strip()) for c in cells])

            if data:
                # Truncate to first 100 rows + header to mirror HTML rendering.
                truncated = data[:101]
                table = Table(truncated, repeatRows=1)
                table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                            ("FONTSIZE", (0, 0), (-1, -1), 8),
                            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ]
                    )
                )
                story.append(table)

            # Row count note
            count_match = re.search(r"(\d+)\s+rows\s+total", results_block)
            if count_match:
                story.append(Spacer(1, 4))
                story.append(
                    Paragraph(f"{count_match.group(1)} rows total", meta_style)
                )

        # --- Footer ---
        story.append(Spacer(1, 20))
        story.append(
            Paragraph("Generated by DataPilot | AI-Powered Data Analytics", footer_style)
        )

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes


# ---------------------------------------------------------------------------
# Internal HTML parsing helpers (lightweight; only for our own generated HTML)
# ---------------------------------------------------------------------------

def _extract_tag_text(html: str, tag: str) -> Optional[str]:
    match = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", html, flags=re.DOTALL | re.IGNORECASE)
    if not match:
        return None
    return _strip_tags(match.group(1)).strip()


def _strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def _extract_block(html: str, css_class: str, containing: Optional[str] = None) -> Optional[str]:
    """Return the inner HTML of the first <div class="..css_class.."> block.

    If ``containing`` is given, only blocks whose contents include that
    substring are returned.
    """
    pattern = rf'<div class="{css_class}">(.*?)</div>'
    for match in re.finditer(pattern, html, flags=re.DOTALL):
        inner = match.group(1)
        if containing is None or containing in inner:
            return inner
    return None


def _extract_section(html: str, heading: str) -> Optional[str]:
    """Return the inner HTML of the ``<div class="section">`` whose <h2> is
    ``heading``."""
    return _extract_block(html, "section", containing=f"<h2>{heading}</h2>")


def _strip_heading(section_html: str, heading: str) -> str:
    """Remove the section's own <h2>heading</h2> from its inner HTML."""
    return re.sub(r"<h2>\s*" + re.escape(heading) + r"\s*</h2>", "", section_html, flags=re.DOTALL)


def _extract_list_items(section_html: str) -> list[str]:
    """Extract escaped <li> texts from the first <ul> in a block."""
    ul_match = re.search(r"<ul>(.*?)</ul>", section_html, flags=re.DOTALL)
    if not ul_match:
        return []
    items = []
    for li in re.findall(r"<li>(.*?)</li>", ul_match.group(1), flags=re.DOTALL):
        text = html_lib.escape(_strip_tags(li).strip())
        if text:
            items.append(text)
    return items


def _extract_paragraph_texts(block_html: str) -> list[str]:
    """Extract escaped paragraph texts (tags stripped) from a block."""
    lines = []
    for p in re.findall(r"<p[^>]*>(.*?)</p>", block_html, flags=re.DOTALL):
        text = html_lib.escape(_strip_tags(p).strip())
        if text:
            lines.append(text)
    return lines


def _extract_div_paragraphs(html: str, css_class: str) -> list[str]:
    """Extract escaped paragraph texts from a named div block."""
    block = _extract_block(html, css_class)
    if not block:
        return []
    return _extract_paragraph_texts(block)
