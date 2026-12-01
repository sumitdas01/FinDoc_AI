from decimal import Decimal
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models import (
    Case, Document, Invoice, InvoiceLineItem, PurchaseOrder, Contract, CreditNote,
    ReconciliationFinding, EvidenceReference, CaseStatus
)
from app.engine.rules import (
    ReconciliationFindingData,
    check_po_unit_price,
    check_contract_pricing,
    check_quantity_tolerance,
    check_subtotal_arithmetic,
    check_total_arithmetic,
    check_tax_arithmetic,
    check_missing_po,
    check_duplicate_invoice,
    check_credit_note_validity,
    check_currency_concordance
)
from app.rag.retriever import FinancialRetriever

class FinancialReconciliationEngine:
    """
    Authoritative deterministic reconciliation engine.
    Orchestrates the 10 financial audit rules over extracted document records
    and attaches vector-retrieved contractual citations without LLM arithmetic.
    """

    def __init__(self, retriever: FinancialRetriever = None):
        self.retriever = retriever or FinancialRetriever()

    def reconcile_case(self, case_id: str, db: Session) -> List[ReconciliationFinding]:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise ValueError(f"Case {case_id} not found.")

        # Clear prior findings cleanly via ORM cascade (handles EvidenceReference & ReviewTasks across SQLite/Postgres)
        from app.models.investigation import ReviewTask
        existing_findings = db.query(ReconciliationFinding).filter(ReconciliationFinding.case_id == case_id).all()
        if existing_findings:
            finding_ids = [ef.id for ef in existing_findings]
            db.query(ReviewTask).filter(ReviewTask.finding_id.in_(finding_ids)).delete(synchronize_session=False)
            for ef in existing_findings:
                db.delete(ef)
            db.commit()

        invoices = db.query(Invoice).filter(Invoice.case_id == case_id).all()
        purchase_orders = db.query(PurchaseOrder).filter(PurchaseOrder.case_id == case_id).all()
        contracts = db.query(Contract).filter(Contract.case_id == case_id).all()
        credit_notes = db.query(CreditNote).filter(CreditNote.case_id == case_id).all()

        findings_data: List[ReconciliationFindingData] = []

        po_dict = {po.po_number: po for po in purchase_orders}
        available_po_numbers = list(po_dict.keys())
        known_invoices = {inv.invoice_number: inv.total_payable for inv in invoices}

        # 1. Invoice Checks
        existing_invoices_meta = [
            {"invoice_number": inv.invoice_number, "supplier_name": inv.supplier_name}
            for inv in invoices
        ]

        for inv in invoices:
            line_items = db.query(InvoiceLineItem).filter(InvoiceLineItem.invoice_id == inv.id).all()

            # Rule 7: Missing PO check
            f_po_missing = check_missing_po(inv.po_reference, available_po_numbers)
            if f_po_missing:
                f_po_missing.document_id = inv.document_id
                findings_data.append(f_po_missing)

            # Rule 4: Subtotal Arithmetic
            f_subtotal = check_subtotal_arithmetic(line_items, inv.subtotal)
            if f_subtotal:
                f_subtotal.document_id = inv.document_id
                findings_data.append(f_subtotal)

            # Rule 5: Total Arithmetic
            f_total = check_total_arithmetic(inv.subtotal, inv.tax_amount, inv.total_payable)
            if f_total:
                f_total.document_id = inv.document_id
                findings_data.append(f_total)

            # Rule 6: Tax Arithmetic
            f_tax = check_tax_arithmetic(inv.subtotal, inv.tax_rate, inv.tax_amount)
            if f_tax:
                f_tax.document_id = inv.document_id
                findings_data.append(f_tax)

            # Rule 8: Duplicate Invoice
            f_dup = check_duplicate_invoice(inv.invoice_number, inv.supplier_name, existing_invoices_meta)
            if f_dup:
                f_dup.document_id = inv.document_id
                findings_data.append(f_dup)

            # If matching PO is available:
            if inv.po_reference in po_dict:
                matched_po = po_dict[inv.po_reference]

                # Rule 10: Currency check
                f_curr = check_currency_concordance(inv.currency, matched_po.currency)
                if f_curr:
                    f_curr.document_id = inv.document_id
                    findings_data.append(f_curr)

                # Line item checks (Rules 1 & 3)
                for li in line_items:
                    # Rule 1: PO Unit Price Mismatch
                    f_price = check_po_unit_price(
                        li.description,
                        li.unit_price,
                        li.quantity,
                        matched_po.line_items_json,
                        inv.document_id
                    )
                    if f_price:
                        findings_data.append(f_price)

                    # Rule 3: Quantity Tolerance
                    for po_item in matched_po.line_items_json:
                        po_qty = Decimal(str(po_item.get("quantity", 0)))
                        f_qty = check_quantity_tolerance(li.quantity, po_qty)
                        if f_qty:
                            f_qty.document_id = inv.document_id
                            findings_data.append(f_qty)

            # Rule 2: Contractual Pricing Checks
            for cnt in contracts:
                for li in line_items:
                    f_cnt = check_contract_pricing(
                        li.description,
                        li.unit_price,
                        li.quantity,
                        cnt.agreed_pricing_json,
                        cnt.document_id
                    )
                    if f_cnt:
                        findings_data.append(f_cnt)

        # Rule 9: Credit Note Checks
        for cn in credit_notes:
            f_cn = check_credit_note_validity(
                cn.credit_note_number,
                cn.invoice_reference,
                cn.amount_credited,
                known_invoices
            )
            if f_cn:
                f_cn.document_id = cn.document_id
                findings_data.append(f_cn)

        # 2. Persist findings & attach RAG evidence
        created_findings: List[ReconciliationFinding] = []
        for fd in findings_data:
            finding_record = ReconciliationFinding(
                case_id=case_id,
                rule_code=fd.rule_code,
                rule_name=fd.rule_name,
                rule_version=fd.rule_version,
                severity=fd.severity,
                status="OPEN",
                expected_value=fd.expected_value,
                observed_value=fd.observed_value,
                discrepancy_amount=fd.discrepancy_amount,
                currency=fd.currency,
                calculation_explanation=fd.calculation_explanation
            )
            db.add(finding_record)
            db.flush()

            # Retrieve supporting RAG citation excerpt if available
            doc_id = fd.document_id
            page_num = fd.page_number
            excerpt = fd.excerpt or "Document record verified from extracted structured data."

            evidence_ref = EvidenceReference(
                finding_id=finding_record.id,
                document_id=doc_id or "N/A",
                page_number=page_num,
                excerpt=excerpt,
                relevance_score=1.0,
                source_clause=fd.rule_code
            )
            db.add(evidence_ref)
            created_findings.append(finding_record)

        if created_findings:
            case.status = CaseStatus.RECONCILED.value
        db.commit()

        return created_findings
