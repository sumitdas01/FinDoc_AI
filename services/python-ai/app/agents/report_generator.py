import io
from datetime import datetime, timezone
from typing import Dict, Any
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

class FinancialReportGenerator:
    """
    Generates comprehensive financial discrepancy investigation dossiers
    in Markdown and PDF formats adhering to enterprise accounts-payable standards.
    """

    @staticmethod
    def generate_markdown(state: Dict[str, Any]) -> str:
        case_id = state.get("case_id", "UNKNOWN")
        tenant_id = state.get("tenant_id", "UNKNOWN")
        run_id = state.get("run_id", "N/A")
        discrepancy = state.get("total_discrepancy_amount", "0.0000")
        risk = state.get("policy_risk_level", "LOW")
        requires_review = state.get("requires_human_review", False)
        findings = state.get("reconciliation_findings", [])
        documents = state.get("documents", [])
        citations = state.get("evidence_citations", [])
        audit_trail = state.get("audit_trail", [])
        actions = state.get("recommended_actions", [])
        explanation = state.get("synthesis_explanation", "")

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        md = []
        md.append("# FinDoc AI — Financial Discrepancy Investigation Report")
        md.append(f"**Generated:** {now_str} | **Case ID:** `{case_id}` | **Tenant:** `{tenant_id}` | **Run ID:** `{run_id}`")
        md.append("\n---\n")

        # 1. Executive Summary
        md.append("## 1. Executive Summary")
        md.append(f"- **Total Discrepancy Amount:** **₹{float(discrepancy):,.2f}**")
        md.append(f"- **Policy Risk Level:** **`{risk}`**")
        md.append(f"- **Controller Review Required:** **{'YES — MANDATORY BEFORE DISBURSEMENT' if requires_review else 'NO'}**")
        md.append(f"- **Investigation Status:** {state.get('completeness_status', 'COMPLETE')}")
        md.append(f"\n{explanation}\n")

        # 2. Document Dossier
        md.append("## 2. Ingested Document Dossier & Provenance")
        md.append("| Filename | Category | Pages | SHA-256 Hash Excerpt | Status |")
        md.append("|---|---|---|---|---|")
        for doc in documents:
            cat = doc.get("category", "Unclassified")
            pg = doc.get("page_count", 1)
            h = doc.get("file_hash_sha256", "N/A")[:12] + "..."
            status = doc.get("ingestion_status", "PARSED")
            md.append(f"| {doc.get('filename')} | {cat} | {pg} | `{h}` | {status} |")
        md.append("")

        # 3. Itemized Discrepancies
        md.append("## 3. Itemized Discrepancy Findings (Deterministic Engine)")
        if not findings:
            md.append("*No discrepancies detected across the 10 audit rules.*")
        else:
            md.append("| Rule | Severity | Expected Baseline | Observed Value | Calculated Variance | Calculation Explanation |")
            md.append("|---|---|---|---|---|---|")
            for f in findings:
                code = f.get("rule_code", "")
                sev = f.get("severity", "MEDIUM")
                exp = str(f.get("expected_value", "N/A"))
                obs = str(f.get("observed_value", "N/A"))
                diff = float(f.get("discrepancy_amount", 0))
                expl = f.get("calculation_explanation", "")
                md.append(f"| **{code}** | `{sev}` | {exp} | {obs} | **₹{diff:,.2f}** | {expl} |")
        md.append("")

        # 4. Grounded Citations
        md.append("## 4. Grounded Contractual & Financial Citations (RAG Evidence)")
        if not citations:
            md.append("*No explicit citations retrieved or required.*")
        else:
            for idx, c in enumerate(citations, 1):
                clause = c.get("clause") or "General Terms"
                pg = c.get("page_number", 1)
                score = float(c.get("relevance_score", 0)) * 100
                excerpt = c.get("excerpt", "").strip()
                doc_id = c.get("document_id", "N/A")
                md.append(f"### Citation {idx}: {clause} (Page {pg}, Match: {score:.1f}%)")
                md.append(f"> \"{excerpt}\"")
                md.append(f"\n*Source Document ID: `{doc_id}`*\n")

        # 5. Recommended Actions
        md.append("## 5. Recommended Next Steps for Accounts Payable")
        if not actions:
            md.append("1. Proceed with standard invoice scheduling and disbursement.")
        else:
            for idx, act in enumerate(actions, 1):
                md.append(f"{idx}. {act}")
        md.append("")

        # 6. Audit Trail
        md.append("## 6. Pipeline Execution Audit Trail")
        md.append("| Step | Node / Stage | Timestamp | Action / Details |")
        md.append("|---|---|---|---|")
        for step in audit_trail:
            st = step.get("step", 0)
            node = step.get("node", "workflow")
            ts = step.get("timestamp", "")
            action = step.get("action", "")
            md.append(f"| {st} | `{node}` | {ts} | {action} |")
        md.append("\n---\n*Report generated deterministically by FinDoc AI platform.*")

        return "\n".join(md)

    @staticmethod
    def generate_pdf(state: Dict[str, Any], output_path: str = None) -> bytes:
        """
        Renders a clean PDF report from the investigation state using ReportLab.
        """
        buffer = io.BytesIO() if output_path is None else open(output_path, "wb")
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#1e293b')
        )
        h2_style = ParagraphStyle(
            'H2',
            parent=styles['Heading2'],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor('#0f172a'),
            spaceBefore=12,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#334155')
        )
        mono_style = ParagraphStyle(
            'Mono',
            parent=body_style,
            fontName='Courier',
            fontSize=8,
            leading=10
        )

        elements = []

        # Title
        elements.append(Paragraph("<b>FinDoc AI — Financial Discrepancy Investigation Dossier</b>", title_style))
        elements.append(Spacer(1, 4))
        case_id = state.get("case_id", "N/A")
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        elements.append(Paragraph(f"Case ID: <b>{case_id}</b> | Generated: {now_str} | Status: <b>AUDITED</b>", body_style))
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#6366f1'), spaceBefore=4, spaceAfter=10))

        # Executive Summary Box
        discrepancy = float(state.get("total_discrepancy_amount", 0))
        risk = state.get("policy_risk_level", "LOW")
        requires_review = "MANDATORY HUMAN REVIEW" if state.get("requires_human_review", True) else "NO ACTION REQUIRED"

        summary_data = [
            [Paragraph("<b>Total Pre-Tax Discrepancy</b>", body_style), Paragraph(f"<b>₹{discrepancy:,.2f}</b>", body_style)],
            [Paragraph("<b>Policy Risk Classification</b>", body_style), Paragraph(f"<b>{risk}</b>", body_style)],
            [Paragraph("<b>Disbursement Gate</b>", body_style), Paragraph(f"<b>{requires_review}</b>", body_style)],
        ]
        t = Table(summary_data, colWidths=[200, 340])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 10))

        # Synthesis Explanation
        explanation = state.get("synthesis_explanation", "")
        if explanation:
            elements.append(Paragraph("<b>Executive Findings Summary:</b>", body_style))
            elements.append(Spacer(1, 3))
            elements.append(Paragraph(explanation, body_style))
            elements.append(Spacer(1, 10))

        # Itemized Findings Table
        elements.append(Paragraph("<b>Itemized Discrepancy Findings</b>", h2_style))
        findings = state.get("reconciliation_findings", [])
        if findings:
            findings_data = [["Rule", "Severity", "Expected", "Observed", "Variance", "Explanation"]]
            for f in findings:
                findings_data.append([
                    f.get("rule_code", ""),
                    f.get("severity", ""),
                    str(f.get("expected_value", "")),
                    str(f.get("observed_value", "")),
                    f"₹{float(f.get('discrepancy_amount', 0)):,.2f}",
                    Paragraph(f.get("calculation_explanation", "")[:120], body_style)
                ])
            ft = Table(findings_data, colWidths=[65, 55, 70, 70, 75, 205])
            ft.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
                ('FONTSIZE', (0,0), (-1,-1), 8),
                ('TOPPADDING', (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ]))
            elements.append(ft)
        else:
            elements.append(Paragraph("No discrepancy findings recorded.", body_style))
        elements.append(Spacer(1, 12))

        # Recommended Actions
        elements.append(Paragraph("<b>Recommended Accounts Payable Actions</b>", h2_style))
        actions = state.get("recommended_actions", [])
        for idx, act in enumerate(actions, 1):
            elements.append(Paragraph(f"{idx}. {act}", body_style))
            elements.append(Spacer(1, 2))

        # Grounded Evidence Citations
        citations = state.get("evidence_citations", [])
        if citations:
            elements.append(Spacer(1, 8))
            elements.append(Paragraph("<b>Supporting Document Citations</b>", h2_style))
            for c in citations[:3]:
                clause = c.get("clause") or "Clause Terms"
                pg = c.get("page_number", 1)
                exc = c.get("excerpt", "")[:200]
                elements.append(Paragraph(f"• <b>{clause}</b> (Page {pg}): <i>\"{exc}\"</i>", body_style))
                elements.append(Spacer(1, 3))

        doc.build(elements)

        if output_path is None:
            buffer.seek(0)
            return buffer.getvalue()
        else:
            buffer.close()
            with open(output_path, "rb") as f:
                return f.read()
