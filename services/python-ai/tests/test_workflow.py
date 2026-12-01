import uuid
import pytest
from decimal import Decimal
from app.agents.workflow import run_investigation_workflow, build_investigation_graph
from app.agents.report_generator import FinancialReportGenerator

@pytest.fixture
def workflow_case(client):
    suffix = uuid.uuid4().hex[:8]

    # 1. Create Case
    c_resp = client.post("/api/v1/cases", json={
        "tenant_id": f"tenant-wf-{suffix}",
        "title": "Supplier Overcharge Bounded LangGraph Investigation",
        "description": "Comprehensive audit of PO-2026-8891 vs INV-2026-901 and CNT-2026-004",
        "created_by": "lead_investigator@findoc.local"
    })
    assert c_resp.status_code in [200, 201]
    case_data = c_resp.json()
    case_id = case_data["id"]

    # 2. Upload Invoice with PO Ref
    invoice_content = b"""
    TAX INVOICE
    TechCorp Solutions Pvt Ltd
    Invoice #: INV-2026-901
    PO Ref: PO-2026-8891
    # Item Description Qty Unit Price Tax Rate Total
    1 Enterprise Cloud Infrastructure License 100 1,200.00 18.0% 120,000.00
    Subtotal: INR 120,000.00
    GST Tax (18%): INR 21,600.00
    Total Payable: INR 141,600.00
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("invoice.txt", invoice_content, "text/plain")}
    )

    # 3. Upload Purchase Order
    po_content = b"""
    PURCHASE ORDER
    PO Number: PO-2026-8891
    VENDOR: TechCorp Solutions Pvt Ltd
    # Item Description Agreed Qty Agreed Unit Price Total (INR)
    1 Enterprise Cloud Infrastructure License 100 INR 1,000.00 INR 100,000.00
    Agreed Subtotal: INR 100,000.00
    Total Authorized: INR 118,000.00
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("po.txt", po_content, "text/plain")}
    )

    # 4. Upload Contract
    cnt_content = b"""
    MASTER SERVICES AGREEMENT
    CONTRACT ID: CNT-2026-004
    PARTIES: TechCorp Solutions Pvt Ltd and Client Corp
    PRICING CLAUSE:
    Contractor agreed maximum unit price is INR 1,000.00 per license.
    Any rate escalation requires prior written amendment.
    Payment terms: Net 30 days from valid invoice receipt.
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("contract.txt", cnt_content, "text/plain")}
    )

    class CaseObj:
        id = case_id
        tenant_id = f"tenant-wf-{suffix}"

    return CaseObj()


def test_langgraph_workflow_end_to_end(workflow_case):
    """
    Tests the complete bounded LangGraph state workflow from ingestion check
    to 10-rule reconciliation, RAG retrieval, synthesis, policy routing, and report compilation.
    """
    final_state = run_investigation_workflow(case_id=workflow_case.id, max_steps=10)

    assert final_state["completeness_status"] == "COMPLETE"
    assert len(final_state["documents"]) == 3
    assert final_state["extracted_data_available"] is True

    # Deterministic reconciliation must detect the exact ₹20,000 difference
    assert float(final_state["total_discrepancy_amount"]) == 20000.0
    assert len(final_state["reconciliation_findings"]) > 0

    # Policy gate must trigger human controller review
    assert final_state["policy_risk_level"] == "CRITICAL"
    assert final_state["requires_human_review"] is True
    assert "₹20,000.00" in final_state["human_review_reason"]

    # Audit trail must document every node execution
    assert len(final_state["audit_trail"]) >= 6
    nodes_executed = [step["node"] for step in final_state["audit_trail"]]
    assert "review_document_completeness" in nodes_executed
    assert "execute_reconciliation" in nodes_executed
    assert "route_human_review" in nodes_executed
    assert "generate_dossier_report" in nodes_executed

    # Markdown dossier checks
    report_md = final_state["report_markdown"]
    assert "# FinDoc AI — Financial Discrepancy Investigation Report" in report_md
    assert "₹20,000.00" in report_md
    assert "CRITICAL" in report_md
    assert "RULE_PO_PRICE_MISMATCH" in report_md or "PRICE_MISMATCH" in report_md


def test_report_generator_pdf(workflow_case):
    """
    Tests PDF generation of the investigation dossier.
    """
    sample_state = {
        "case_id": workflow_case.id,
        "total_discrepancy_amount": "20000.00",
        "policy_risk_level": "CRITICAL",
        "requires_human_review": True,
        "synthesis_explanation": "Identified ₹20,000 overcharge against agreed purchase order terms.",
        "reconciliation_findings": [
            {
                "rule_code": "RULE_PO_PRICE_MISMATCH",
                "severity": "CRITICAL",
                "expected_value": "1000.00",
                "observed_value": "1200.00",
                "discrepancy_amount": "20000.00",
                "calculation_explanation": "Invoice unit price 1200.00 exceeds PO unit price 1000.00."
            }
        ],
        "recommended_actions": [
            "Request Debit Note for ₹20,000 overcharge.",
            "Hold invoice payment pending supplier adjustment."
        ],
        "evidence_citations": [
            {
                "clause": "Pricing Clause",
                "page_number": 1,
                "relevance_score": 0.92,
                "excerpt": "Contractor agreed maximum unit price is INR 1,000.00 per license."
            }
        ]
    }

    pdf_bytes = FinancialReportGenerator.generate_pdf(sample_state)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")


def test_investigation_api_endpoints(client, workflow_case):
    """
    Tests REST API endpoints for agent investigation, report retrieval, PDF export,
    and human controller task review.
    """
    # 1. Trigger investigation via POST
    res_inv = client.post(f"/api/v1/cases/{workflow_case.id}/investigate")
    assert res_inv.status_code == 200
    inv_data = res_inv.json()
    assert inv_data["status"] == "COMPLETED"
    assert float(inv_data["total_discrepancy_amount"]) == 20000.0
    assert inv_data["policy_risk_level"] == "CRITICAL"
    assert inv_data["requires_human_review"] is True

    # 2. Get report via GET
    res_rep = client.get(f"/api/v1/cases/{workflow_case.id}/report")
    assert res_rep.status_code == 200
    rep_data = res_rep.json()
    assert rep_data["case_id"] == workflow_case.id
    assert rep_data["requires_human_review"] is True

    # 3. Download PDF report
    res_pdf = client.get(f"/api/v1/cases/{workflow_case.id}/report/pdf")
    assert res_pdf.status_code == 200
    assert res_pdf.headers["content-type"] == "application/pdf"
    assert res_pdf.content.startswith(b"%PDF")

    # 4. List review tasks
    res_tasks = client.get(f"/api/v1/cases/{workflow_case.id}/review-tasks")
    assert res_tasks.status_code == 200
    tasks = res_tasks.json()
    assert len(tasks) > 0
    task_id = tasks[0]["id"]

    # 5. Controller decides on review task
    res_dec = client.post(
        f"/api/v1/cases/{workflow_case.id}/review-tasks/{task_id}/decision",
        json={"decision": "APPROVE", "rationale": "Verified with vendor; issuing formal Debit Note."}
    )
    assert res_dec.status_code == 200
    dec_data = res_dec.json()
    assert dec_data["status"] == "APPROVED"
    assert dec_data["decision"] == "APPROVE"
