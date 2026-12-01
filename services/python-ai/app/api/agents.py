from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.case import Case
from app.models.reconciliation import ReconciliationFinding, EvidenceReference
from app.models.investigation import InvestigationRun, InvestigationReport, ReviewTask, WorkflowStatus, ReviewTaskStatus
from app.agents.workflow import run_investigation_workflow
from app.agents.report_generator import FinancialReportGenerator

router = APIRouter(tags=["Agent Investigation & Reporting"])

class ReviewDecisionRequest(BaseModel):
    decision: str  # "APPROVE", "REJECT", "ESCALATE"
    rationale: str
    reviewer: Optional[str] = "finance_controller@findoc.local"

@router.post("/cases/{case_id}/investigate", status_code=status.HTTP_200_OK)
def trigger_case_investigation(case_id: str, db: Session = Depends(get_db)):
    """
    Executes the bounded LangGraph financial discrepancy investigation workflow.
    Coordinates document completeness, extraction verification, 10-rule reconciliation,
    RAG evidence retrieval, synthesis, policy routing, and report generation.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    try:
        final_state = run_investigation_workflow(case_id=case_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Investigation workflow failed: {str(e)}")

    return {
        "case_id": case_id,
        "run_id": final_state.get("run_id"),
        "status": "COMPLETED",
        "completeness_status": final_state.get("completeness_status"),
        "total_discrepancy_amount": final_state.get("total_discrepancy_amount"),
        "policy_risk_level": final_state.get("policy_risk_level"),
        "requires_human_review": final_state.get("requires_human_review"),
        "findings_count": len(final_state.get("reconciliation_findings", [])),
        "citations_count": len(final_state.get("evidence_citations", [])),
        "steps_executed": final_state.get("step_count"),
        "recommended_actions": final_state.get("recommended_actions"),
        "synthesis_explanation": final_state.get("synthesis_explanation"),
        "report_markdown": final_state.get("report_markdown")
    }

@router.get("/cases/{case_id}/report", status_code=status.HTTP_200_OK)
def get_case_report(case_id: str, db: Session = Depends(get_db)):
    """
    Retrieves the persisted enterprise investigation report for a case.
    """
    report = db.query(InvestigationReport).filter(
        InvestigationReport.case_id == case_id
    ).order_by(InvestigationReport.created_at.desc()).first()

    if not report:
        raise HTTPException(status_code=404, detail="Investigation report has not been generated for this case yet.")

    return {
        "id": report.id,
        "case_id": report.case_id,
        "run_id": report.run_id,
        "executive_summary": report.executive_summary,
        "findings_summary": report.findings_summary,
        "contractual_analysis": report.contractual_analysis,
        "recommended_actions": report.recommended_actions,
        "requires_human_review": report.requires_human_review,
        "report_data": report.report_data_json,
        "created_at": report.created_at
    }

@router.get("/cases/{case_id}/report/pdf")
def download_case_report_pdf(case_id: str, db: Session = Depends(get_db)):
    """
    Renders and streams the compiled financial investigation dossier as a PDF download.
    """
    report = db.query(InvestigationReport).filter(
        InvestigationReport.case_id == case_id
    ).order_by(InvestigationReport.created_at.desc()).first()

    if not report:
        raise HTTPException(status_code=404, detail="No report found to render PDF.")

    db_findings = db.query(ReconciliationFinding).filter(ReconciliationFinding.case_id == case_id).all()
    finding_ids = [f.id for f in db_findings]
    ev_refs = db.query(EvidenceReference).filter(EvidenceReference.finding_id.in_(finding_ids)).all() if finding_ids else []

    state_data = {
        "case_id": case_id,
        "total_discrepancy_amount": report.report_data_json.get("total_discrepancy", "0.00"),
        "policy_risk_level": report.report_data_json.get("risk_level", "LOW"),
        "requires_human_review": report.requires_human_review,
        "synthesis_explanation": report.executive_summary,
        "reconciliation_findings": [
            {
                "rule_code": f.rule_code,
                "severity": f.severity,
                "expected_value": f.expected_value,
                "observed_value": f.observed_value,
                "discrepancy_amount": str(f.discrepancy_amount),
                "calculation_explanation": f.calculation_explanation
            }
            for f in db_findings
        ],
        "evidence_citations": [
            {
                "clause": er.source_clause or "Document Evidence",
                "page_number": er.page_number,
                "excerpt": er.excerpt,
                "relevance_score": er.relevance_score
            }
            for er in ev_refs
        ],
        "recommended_actions": report.recommended_actions.split("\n") if report.recommended_actions else []
    }

    pdf_bytes = FinancialReportGenerator.generate_pdf(state_data)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=FinDoc_Investigation_{case_id[:8]}.pdf"}
    )

@router.get("/cases/{case_id}/runs", status_code=status.HTTP_200_OK)
def list_case_investigation_runs(case_id: str, db: Session = Depends(get_db)):
    """
    Lists historical execution runs for auditability and compliance.
    """
    runs = db.query(InvestigationRun).filter(
        InvestigationRun.case_id == case_id
    ).order_by(InvestigationRun.created_at.desc()).all()

    return [
        {
            "id": r.id,
            "status": r.status,
            "current_node": r.current_node,
            "error_message": r.error_message,
            "state_summary": r.state_payload,
            "created_at": r.created_at,
            "completed_at": r.completed_at
        }
        for r in runs
    ]

@router.get("/cases/{case_id}/review-tasks", status_code=status.HTTP_200_OK)
def list_case_review_tasks(case_id: str, db: Session = Depends(get_db)):
    """
    Lists human-in-the-loop review tasks for case findings.
    """
    tasks = db.query(ReviewTask).filter(ReviewTask.case_id == case_id).all()
    return [
        {
            "id": t.id,
            "case_id": t.case_id,
            "finding_id": t.finding_id,
            "assigned_to": t.assigned_to,
            "status": t.status,
            "decision": t.decision,
            "decision_rationale": t.decision_rationale,
            "decided_at": t.decided_at,
            "created_at": t.created_at
        }
        for t in tasks
    ]

@router.post("/cases/{case_id}/review-tasks/{task_id}/decision", status_code=status.HTTP_200_OK)
def submit_review_decision(case_id: str, task_id: str, payload: ReviewDecisionRequest, db: Session = Depends(get_db)):
    """
    Records a human controller's decision (APPROVE, REJECT, ESCALATE) with audit rationale.
    """
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id, ReviewTask.case_id == case_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found.")

    task.status = ReviewTaskStatus.APPROVED.value if payload.decision == "APPROVE" else (
        ReviewTaskStatus.REJECTED.value if payload.decision == "REJECT" else ReviewTaskStatus.ESCALATED.value
    )
    task.decision = payload.decision
    task.decision_rationale = payload.rationale
    task.decided_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "task_id": task.id,
        "status": task.status,
        "decision": task.decision,
        "decided_at": task.decided_at
    }

@router.get("/cases/{case_id}/policy/evaluate", status_code=status.HTTP_200_OK)
def evaluate_case_business_policy(case_id: str, db: Session = Depends(get_db)):
    """
    Evaluates enterprise payment authorization policy against Spring Boot Java microservice
    at port 8082, with high-availability policy fallback if the Java service is offline.
    """
    import httpx
    from decimal import Decimal
    from app.models.reconciliation import ReconciliationFinding

    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    findings = db.query(ReconciliationFinding).filter(ReconciliationFinding.case_id == case_id).all()
    total_discrepancy = sum([f.discrepancy_amount for f in findings]) if findings else Decimal("0.00")
    critical_or_high = any(f.severity in ["CRITICAL", "HIGH"] for f in findings)
    highest_severity = "CRITICAL" if any(f.severity == "CRITICAL" for f in findings) else ("HIGH" if critical_or_high else "MEDIUM")

    java_payload = {
        "caseId": case_id,
        "totalDiscrepancyAmount": float(total_discrepancy),
        "findingCount": len(findings),
        "highestSeverity": highest_severity,
        "currency": "INR"
    }

    # Attempt to query Spring Boot Java service with fast fail-over
    target_url = settings.POLICY_SERVICE_URL
    if "localhost" in target_url:
        # Use 127.0.0.1 directly to avoid Windows IPv6 localhost resolution delay
        java_urls = [target_url.replace("localhost", "127.0.0.1")]
    else:
        java_urls = [target_url]

    fast_timeout = httpx.Timeout(0.5, connect=0.25)
    for url in java_urls:
        try:
            with httpx.Client(timeout=fast_timeout) as http_client:
                resp = http_client.post(url, json=java_payload)
                if resp.status_code == 200:
                    data = resp.json()
                    data["service_origin"] = "Java Spring Boot Microservice (Port 8082)"
                    return data
        except Exception:
            continue

    # Embedded fallback evaluation
    approval_required = True
    required_role = "FINANCIAL_ANALYST"
    risk_level = "LOW"
    exceeded_by = 0.0
    notes = []

    if total_discrepancy <= Decimal("1000.00") and len(findings) <= 1:
        approval_required = False
        risk_level = "MINIMAL"
        notes.append("Discrepancy within nominal tolerance (<= INR 1,000.00). Eligible for standard resolution.")
    elif total_discrepancy > Decimal("10000.00"):
        approval_required = True
        required_role = "HEAD_OF_FINANCE"
        risk_level = "CRITICAL"
        exceeded_by = float(total_discrepancy - Decimal("10000.00"))
        notes.append("Discrepancy exceeds major threshold (> INR 10,000.00). Requires Head of Finance authorization.")
    else:
        approval_required = True
        required_role = "FINANCIAL_CONTROLLER"
        risk_level = "ELEVATED"
        notes.append("Discrepancy exceeds analyst autonomy threshold. Controller review mandated.")

    return {
        "caseId": case_id,
        "approvalRequired": approval_required,
        "requiredRole": required_role,
        "riskLevel": risk_level,
        "exceededBy": exceeded_by,
        "policyNotes": notes,
        "service_origin": "Embedded Business Policy Engine"
    }

