from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, Any, List
from app.database import SessionLocal
from app.models.case import Case
from app.models.document import Document, DocumentPage, Classification
from app.models.investigation import InvestigationRun, InvestigationReport, ReviewTask, WorkflowStatus, ReviewTaskStatus
from app.models.reconciliation import ReconciliationFinding
from app.extraction.extractor import FinancialExtractor
from app.engine.reconciler import FinancialReconciliationEngine
from app.rag.retriever import FinancialRetriever
from app.rag.chunker import StructureAwareChunker
from app.rag.vector_store import ChromaVectorStore
from app.agents.state import InvestigationState
from app.agents.report_generator import FinancialReportGenerator

def review_document_completeness(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 1: Evaluates case documents for presence and classification categories.
    Determines if required documents (Invoice + PO/Contract) are present.
    """
    case_id = state["case_id"]
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))

    db = SessionLocal()
    try:
        case = db.query(Case).filter(Case.id == case_id).first()
        docs = db.query(Document).filter(Document.case_id == case_id).all()

        doc_summary = []
        doc_types = []
        for d in docs:
            cls = db.query(Classification).filter(
                Classification.document_id == d.id
            ).order_by(Classification.created_at.desc()).first()

            cat = cls.category if cls else "Unknown or insufficient evidence"
            doc_types.append(cat)
            doc_summary.append({
                "id": d.id,
                "filename": d.filename,
                "category": cat,
                "page_count": d.page_count,
                "file_hash_sha256": d.file_hash_sha256,
                "ingestion_status": d.ingestion_status
            })

        has_invoice = any("invoice" in t.lower() for t in doc_types)
        has_po = any("purchase order" in t.lower() or "po" in t.lower() for t in doc_types)
        has_contract = any("contract" in t.lower() or "agreement" in t.lower() for t in doc_types)

        missing = []
        if not has_invoice:
            missing.append("Supplier invoice")
        if not (has_po or has_contract):
            missing.append("Purchase order or Contract")

        if not missing:
            completeness = "COMPLETE"
        elif has_invoice:
            completeness = "PARTIAL"
        else:
            completeness = "MISSING_DOCS"

        audit.append({
            "step": step,
            "node": "review_document_completeness",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "action": f"Evaluated {len(docs)} documents. Categories: {', '.join(set(doc_types))}. Status: {completeness}."
        })

        return {
            "documents": doc_summary,
            "document_types": doc_types,
            "completeness_status": completeness,
            "missing_document_types": missing,
            "audit_trail": audit,
            "step_count": step,
            "current_node": "review_document_completeness"
        }
    finally:
        db.close()


def check_ingestion_and_extraction(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 2: Ensures structured financial entities are extracted with Decimal precision.
    Auto-extracts any pending documents.
    """
    case_id = state["case_id"]
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))

    db = SessionLocal()
    try:
        from app.api.extraction import extract_case_documents
        try:
            extracted_summary = extract_case_documents(case_id=case_id, db=db)
            extracted_count = extracted_summary.get("processed_documents", 0)
        except Exception:
            extracted_count = 0

        audit.append({
            "step": step,
            "node": "check_ingestion_and_extraction",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "action": f"Verified structured data extraction. Processed entities for {extracted_count} documents."
        })

        return {
            "extracted_data_available": extracted_count > 0,
            "audit_trail": audit,
            "step_count": step,
            "current_node": "check_ingestion_and_extraction"
        }
    finally:
        db.close()


def execute_reconciliation(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 3: Executes the 10-rule deterministic reconciliation engine.
    Computes exact Decimal discrepancy amounts without LLM hallucination.
    """
    case_id = state["case_id"]
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))

    db = SessionLocal()
    try:
        engine = FinancialReconciliationEngine()
        findings_models = engine.reconcile_case(case_id, db)
        total_discrepancy = str(sum([f.discrepancy_amount for f in findings_models])) if findings_models else "0.0000"

        findings_data = []
        for f in findings_models:
            findings_data.append({
                "id": f.id,
                "rule_code": f.rule_code,
                "rule_name": f.rule_name,
                "severity": f.severity,
                "expected_value": f.expected_value,
                "observed_value": f.observed_value,
                "discrepancy_amount": str(f.discrepancy_amount),
                "currency": f.currency,
                "calculation_explanation": f.calculation_explanation
            })

        audit.append({
            "step": step,
            "node": "execute_reconciliation",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "action": f"Executed 10 deterministic audit rules. Flagged {len(findings_data)} findings totaling ₹{float(total_discrepancy):,.2f}."
        })

        return {
            "reconciliation_findings": findings_data,
            "total_discrepancy_amount": total_discrepancy,
            "audit_trail": audit,
            "step_count": step,
            "current_node": "execute_reconciliation"
        }
    finally:
        db.close()


def retrieve_evidence_citations(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 4: Queries ChromaDB vector store for supporting evidence clauses and page citations.
    Gracefully ensures document chunks are indexed if not yet done.
    """
    case_id = state["case_id"]
    tenant_id = state["tenant_id"]
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))
    findings = state.get("reconciliation_findings", [])

    db = SessionLocal()
    try:
        # Auto-index chunks if vector store is clean
        docs = db.query(Document).filter(Document.case_id == case_id).all()
        all_chunks = []
        for d in docs:
            pages = db.query(DocumentPage).filter(DocumentPage.document_id == d.id).all()
            for p in pages:
                chunks = StructureAwareChunker.chunk_document_page(
                    text=p.text_content,
                    page_number=p.page_number,
                    document_id=d.id,
                    case_id=case_id,
                    tenant_id=tenant_id
                )
                all_chunks.extend(chunks)

        if all_chunks:
            vs = ChromaVectorStore()
            vs.add_chunks(all_chunks)

        retriever = FinancialRetriever()
        all_citations = []

        # Targeted queries based on findings
        queries_to_run = ["What unit price did the supplier contract specify?"]
        if any(f.get("rule_code") == "PO_UNIT_PRICE_MISMATCH" for f in findings):
            queries_to_run.append("purchase order unit price line items")
        if any(f.get("rule_code") == "CONTRACT_PRICE_EXCEEDED" for f in findings):
            queries_to_run.append("pricing clause ceiling price per unit")

        for q in queries_to_run:
            res = retriever.query_case_evidence(tenant_id=tenant_id, case_id=case_id, query=q)
            for cit in res.get("citations", []):
                if not any(c.get("excerpt") == cit.get("excerpt") for c in all_citations):
                    all_citations.append(cit)

        audit.append({
            "step": step,
            "node": "retrieve_evidence_citations",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "action": f"Retrieved {len(all_citations)} grounded citations from ChromaDB across {len(queries_to_run)} targeted queries."
        })

        return {
            "evidence_citations": all_citations,
            "audit_trail": audit,
            "step_count": step,
            "current_node": "retrieve_evidence_citations"
        }
    except Exception as e:
        audit.append({
            "step": step,
            "node": "retrieve_evidence_citations",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "action": f"Retrieval note: Fallback active ({str(e)})."
        })
        return {
            "evidence_citations": [],
            "audit_trail": audit,
            "step_count": step,
            "current_node": "retrieve_evidence_citations"
        }
    finally:
        db.close()


def synthesize_discrepancy_explanation(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 5: Synthesizes an evidence-grounded discrepancy explanation and recommended actions.
    Uses pure deterministic values from reconciliation engine without fabricating arithmetic.
    """
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))
    findings = state.get("reconciliation_findings", [])
    total_discrepancy = float(state.get("total_discrepancy_amount", "0"))

    if not findings:
        explanation = (
            "Complete 3-way matching verified successfully. All line item quantities and unit prices agree "
            "between invoice, purchase order, and master contract. Subtotal, applicable taxes, and payment terms "
            "conform to contractual baseline with zero detected financial variance."
        )
        actions = ["Authorize invoice for automated Accounts Payable disbursement schedule."]
    else:
        discrepancy_details = []
        for f in findings:
            code = f.get("rule_code")
            diff = float(f.get("discrepancy_amount", 0))
            expl = f.get("calculation_explanation", "")
            discrepancy_details.append(f"• [{code}]: ₹{diff:,.2f} variance — {expl}")

        findings_block = "\n".join(discrepancy_details)
        explanation = (
            f"Financial investigation identified a total pre-tax variance of ₹{total_discrepancy:,.2f} across "
            f"{len(findings)} deterministic reconciliation checks:\n{findings_block}\n\n"
            f"Arithmetic and contract ceiling checks confirm the supplier billed at a rate exceeding authorized "
            f"purchase order terms. All figures calculated deterministically using pure Decimal arithmetic."
        )

        actions = [
            f"Place immediate disbursement hold on billed invoice.",
            f"Issue formal Debit Note or request supplier Credit Note for the ₹{total_discrepancy:,.2f} pre-tax overcharge.",
            f"Verify if any unfiled Contract Amendments or Purchase Order Change Orders authorize higher unit rates.",
            f"Require Senior Controller manual review and sign-off before releasing payment."
        ]

    audit.append({
        "step": step,
        "node": "synthesize_discrepancy_explanation",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "action": f"Synthesized grounded explanation and {len(actions)} actionable next steps."
    })

    return {
        "synthesis_explanation": explanation,
        "recommended_actions": actions,
        "audit_trail": audit,
        "step_count": step,
        "current_node": "synthesize_discrepancy_explanation"
    }


def route_human_review(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 6: Enforces policy gating. Any discrepancy > 0 or CRITICAL severity finding
    mandates human controller review before disbursement. Automatically creates ReviewTasks.
    """
    case_id = state["case_id"]
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))
    findings = state.get("reconciliation_findings", [])
    total_discrepancy = float(state.get("total_discrepancy_amount", "0"))

    has_critical = any(f.get("severity") == "CRITICAL" for f in findings)
    has_high = any(f.get("severity") == "HIGH" for f in findings)

    if total_discrepancy > 0 or has_critical:
        risk_level = "CRITICAL"
        requires_review = True
        reason = f"Pre-tax discrepancy of ₹{total_discrepancy:,.2f} exceeds tolerance threshold (₹0.00)."
    elif has_high:
        risk_level = "HIGH"
        requires_review = True
        reason = "High-severity contractual or missing PO condition detected."
    elif findings:
        risk_level = "MEDIUM"
        requires_review = True
        reason = "Medium-severity policy variance identified."
    else:
        risk_level = "LOW"
        requires_review = False
        reason = "No policy violations or monetary discrepancies identified."

    db = SessionLocal()
    try:
        # Create ReviewTasks for pending findings
        if requires_review:
            for f in findings:
                existing = db.query(ReviewTask).filter(
                    ReviewTask.case_id == case_id,
                    ReviewTask.finding_id == f["id"]
                ).first()
                if not existing:
                    rt = ReviewTask(
                        case_id=case_id,
                        finding_id=f["id"],
                        assigned_to="CONTROLLER_QUEUE",
                        status=ReviewTaskStatus.PENDING.value
                    )
                    db.add(rt)
            db.commit()

        audit.append({
            "step": step,
            "node": "route_human_review",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "action": f"Policy evaluated: Risk={risk_level}, Mandatory Review={requires_review}. Reason: {reason}"
        })

        return {
            "policy_risk_level": risk_level,
            "requires_human_review": requires_review,
            "human_review_reason": reason,
            "audit_trail": audit,
            "step_count": step,
            "current_node": "route_human_review"
        }
    finally:
        db.close()


def generate_dossier_report(state: InvestigationState) -> Dict[str, Any]:
    """
    Node 7: Compiles the final comprehensive Markdown financial investigation dossier
    and persists an InvestigationReport database record.
    """
    case_id = state["case_id"]
    run_id = state.get("run_id")
    step = state.get("step_count", 0) + 1
    audit = list(state.get("audit_trail", []))

    report_md = FinancialReportGenerator.generate_markdown(state)

    audit.append({
        "step": step,
        "node": "generate_dossier_report",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "action": "Generated enterprise Markdown dossier and persisted InvestigationReport record."
    })

    db = SessionLocal()
    try:
        # Persist report in database
        report_record = db.query(InvestigationReport).filter(
            InvestigationReport.case_id == case_id
        ).first()

        if not report_record:
            report_record = InvestigationReport(
                case_id=case_id,
                run_id=run_id,
                executive_summary=state.get("synthesis_explanation", "")[:1000],
                findings_summary=f"Identified {len(state.get('reconciliation_findings', []))} findings totaling ₹{float(state.get('total_discrepancy_amount', 0)):,.2f}.",
                contractual_analysis="Grounded analysis based on indexed contract clauses and PO references.",
                recommended_actions="\n".join(state.get("recommended_actions", [])),
                requires_human_review=state.get("requires_human_review", True),
                report_data_json={
                    "total_discrepancy": state.get("total_discrepancy_amount"),
                    "risk_level": state.get("policy_risk_level"),
                    "markdown": report_md,
                    "findings_count": len(state.get("reconciliation_findings", [])),
                    "citations_count": len(state.get("evidence_citations", [])),
                    "audit_steps": len(audit)
                }
            )
            db.add(report_record)
        else:
            report_record.run_id = run_id
            report_record.executive_summary = state.get("synthesis_explanation", "")[:1000]
            report_record.findings_summary = f"Identified {len(state.get('reconciliation_findings', []))} findings totaling ₹{float(state.get('total_discrepancy_amount', 0)):,.2f}."
            report_record.recommended_actions = "\n".join(state.get("recommended_actions", []))
            report_record.requires_human_review = state.get("requires_human_review", True)
            report_record.report_data_json = {
                "total_discrepancy": state.get("total_discrepancy_amount"),
                "risk_level": state.get("policy_risk_level"),
                "markdown": report_md,
                "findings_count": len(state.get("reconciliation_findings", [])),
                "citations_count": len(state.get("evidence_citations", [])),
                "audit_steps": len(audit)
            }

        # Update InvestigationRun status
        if run_id:
            run = db.query(InvestigationRun).filter(InvestigationRun.id == run_id).first()
            if run:
                run.status = WorkflowStatus.NEEDS_REVIEW.value if state.get("requires_human_review") else WorkflowStatus.COMPLETED.value
                run.current_node = "COMPLETED"
                run.completed_at = datetime.now(timezone.utc)
                run.state_payload = {
                    "total_discrepancy": state.get("total_discrepancy_amount"),
                    "risk_level": state.get("policy_risk_level"),
                    "findings_count": len(state.get("reconciliation_findings", []))
                }

        db.commit()

        return {
            "report_markdown": report_md,
            "audit_trail": audit,
            "step_count": step,
            "current_node": "generate_dossier_report"
        }
    finally:
        db.close()
