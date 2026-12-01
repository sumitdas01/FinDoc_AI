from decimal import Decimal
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    Case, Document, DocumentPage, Classification,
    ExtractedField, Invoice, InvoiceLineItem, PurchaseOrder, Contract, CreditNote,
    IngestionStatus, DocumentCategory
)
from app.extraction.extractor import FinancialExtractor
from app.extraction.normalizer import parse_financial_date

router = APIRouter(tags=["Extraction"])

@router.post("/cases/{case_id}/extract", status_code=status.HTTP_200_OK)
def extract_case_documents(case_id: str, db: Session = Depends(get_db)):
    """
    Extracts structured financial fields and line items across all case documents.
    Stores provenanced field data in extracted_fields and domain tables.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    docs = db.query(Document).filter(Document.case_id == case_id).all()
    if not docs:
        raise HTTPException(status_code=400, detail="No documents available in this case for extraction.")

    extracted_summary = []

    for doc in docs:
        # Fetch pages
        pages = db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).order_by(DocumentPage.page_number.asc()).all()
        pages_text = [(p.page_number, p.text_content) for p in pages]

        # Fetch latest classification category
        latest_c = db.query(Classification).filter(Classification.document_id == doc.id).order_by(Classification.created_at.desc()).first()
        category = latest_c.category if latest_c else DocumentCategory.UNKNOWN.value

        doc.ingestion_status = IngestionStatus.EXTRACTING.value
        db.commit()

        def _persist_provenance_if_needed(records: List[Dict[str, Any]]) -> None:
            has_existing_fields = db.query(ExtractedField.id).filter(
                ExtractedField.document_id == doc.id
            ).first()
            if has_existing_fields:
                return
            for rec in records:
                db.add(ExtractedField(
                    document_id=doc.id,
                    field_name=rec["field_name"],
                    field_value=rec["field_value"],
                    data_type=rec["data_type"],
                    page_number=rec["page_number"],
                    supporting_text=rec["supporting_text"],
                    confidence=Decimal(str(rec["confidence"])),
                    validation_status=rec["validation_status"]
                ))

        if category == DocumentCategory.SUPPLIER_INVOICE.value:
            inv_schema, provenance = FinancialExtractor.extract_invoice(pages_text)
            
            # Save or update Invoice
            existing_inv = db.query(Invoice).filter(Invoice.document_id == doc.id).first()
            if not existing_inv:
                inv_record = Invoice(
                    case_id=case.id,
                    document_id=doc.id,
                    supplier_name=inv_schema.supplier_name,
                    invoice_number=inv_schema.invoice_number,
                    invoice_date=parse_financial_date(inv_schema.invoice_date),
                    due_date=parse_financial_date(inv_schema.due_date),
                    po_reference=inv_schema.po_reference,
                    currency=inv_schema.currency,
                    subtotal=inv_schema.subtotal,
                    tax_rate=inv_schema.tax_rate,
                    tax_amount=inv_schema.tax_amount,
                    total_payable=inv_schema.total_payable,
                    payment_terms=inv_schema.payment_terms
                )
                db.add(inv_record)
                db.flush()

                for item in inv_schema.line_items:
                    li_record = InvoiceLineItem(
                        invoice_id=inv_record.id,
                        line_number=item.line_number,
                        description=item.description,
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                        discount=item.discount,
                        tax_rate=item.tax_rate,
                        line_total=item.line_total
                    )
                    db.add(li_record)

            _persist_provenance_if_needed(provenance)

            doc.ingestion_status = IngestionStatus.EXTRACTED.value
            extracted_summary.append({
                "document_id": doc.id,
                "filename": doc.filename,
                "type": "Invoice",
                "invoice_number": inv_schema.invoice_number,
                "total_payable": float(inv_schema.total_payable),
                "line_items_count": len(inv_schema.line_items)
            })

        elif category == DocumentCategory.PURCHASE_ORDER.value:
            po_schema, provenance = FinancialExtractor.extract_purchase_order(pages_text)
            
            existing_po = db.query(PurchaseOrder).filter(PurchaseOrder.document_id == doc.id).first()
            if not existing_po:
                po_record = PurchaseOrder(
                    case_id=case.id,
                    document_id=doc.id,
                    po_number=po_schema.po_number,
                    supplier_name=po_schema.supplier_name,
                    order_date=parse_financial_date(po_schema.order_date),
                    currency=po_schema.currency,
                    subtotal=po_schema.subtotal,
                    tax_amount=po_schema.tax_amount,
                    total_amount=po_schema.total_amount,
                    delivery_terms=po_schema.delivery_terms,
                    line_items_json=po_schema.line_items
                )
                db.add(po_record)

            _persist_provenance_if_needed(provenance)

            doc.ingestion_status = IngestionStatus.EXTRACTED.value
            extracted_summary.append({
                "document_id": doc.id,
                "filename": doc.filename,
                "type": "PurchaseOrder",
                "po_number": po_schema.po_number,
                "total_authorized": float(po_schema.total_amount)
            })

        elif category == DocumentCategory.CONTRACT_AGREEMENT.value:
            cnt_schema, provenance = FinancialExtractor.extract_contract(pages_text)
            
            existing_cnt = db.query(Contract).filter(Contract.document_id == doc.id).first()
            if not existing_cnt:
                cnt_record = Contract(
                    case_id=case.id,
                    document_id=doc.id,
                    contract_number=cnt_schema.contract_number,
                    title=cnt_schema.title,
                    parties=cnt_schema.parties,
                    effective_date=parse_financial_date(cnt_schema.effective_date),
                    expiry_date=parse_financial_date(cnt_schema.expiry_date),
                    agreed_pricing_json={k: float(v) for k, v in cnt_schema.agreed_pricing.items()},
                    payment_terms=cnt_schema.payment_terms,
                    currency=cnt_schema.currency
                )
                db.add(cnt_record)

            _persist_provenance_if_needed(provenance)

            doc.ingestion_status = IngestionStatus.EXTRACTED.value
            extracted_summary.append({
                "document_id": doc.id,
                "filename": doc.filename,
                "type": "Contract",
                "contract_number": cnt_schema.contract_number,
                "agreed_pricing": {k: float(v) for k, v in cnt_schema.agreed_pricing.items()}
            })

        elif category == DocumentCategory.CREDIT_NOTE.value:
            cn_schema, provenance = FinancialExtractor.extract_credit_note(pages_text)
            existing_cn = db.query(CreditNote).filter(CreditNote.document_id == doc.id).first()
            if not existing_cn:
                cn_record = CreditNote(
                    case_id=case.id,
                    document_id=doc.id,
                    credit_note_number=cn_schema.credit_note_number,
                    invoice_reference=cn_schema.invoice_reference,
                    amount_credited=cn_schema.amount_credited,
                    currency=cn_schema.currency,
                    reason_for_credit=cn_schema.reason_for_credit
                )
                db.add(cn_record)

            _persist_provenance_if_needed(provenance)

            doc.ingestion_status = IngestionStatus.EXTRACTED.value
            extracted_summary.append({
                "document_id": doc.id,
                "filename": doc.filename,
                "type": "CreditNote",
                "credit_note_number": cn_schema.credit_note_number,
                "amount_credited": float(cn_schema.amount_credited)
            })

    db.commit()
    return {
        "case_id": case_id,
        "processed_documents": len(extracted_summary),
        "entities": extracted_summary
    }

@router.get("/cases/{case_id}/extracted", status_code=status.HTTP_200_OK)
def get_case_extracted_data(case_id: str, db: Session = Depends(get_db)):
    """Fetches all extracted financial data, line items, and field provenance records."""
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    invoices = db.query(Invoice).filter(Invoice.case_id == case_id).all()
    purchase_orders = db.query(PurchaseOrder).filter(PurchaseOrder.case_id == case_id).all()
    contracts = db.query(Contract).filter(Contract.case_id == case_id).all()
    credit_notes = db.query(CreditNote).filter(CreditNote.case_id == case_id).all()

    # Get provenance fields
    docs = db.query(Document).filter(Document.case_id == case_id).all()
    doc_ids = [d.id for d in docs]
    provenance_records = db.query(ExtractedField).filter(ExtractedField.document_id.in_(doc_ids)).all()

    inv_list = []
    for inv in invoices:
        items = db.query(InvoiceLineItem).filter(InvoiceLineItem.invoice_id == inv.id).all()
        inv_list.append({
            "id": inv.id,
            "document_id": inv.document_id,
            "invoice_number": inv.invoice_number,
            "supplier_name": inv.supplier_name,
            "invoice_date": str(inv.invoice_date) if inv.invoice_date else None,
            "due_date": str(inv.due_date) if inv.due_date else None,
            "po_reference": inv.po_reference,
            "subtotal": float(inv.subtotal),
            "tax_amount": float(inv.tax_amount),
            "total_payable": float(inv.total_payable),
            "currency": inv.currency,
            "payment_terms": inv.payment_terms,
            "line_items": [{
                "line_number": li.line_number,
                "description": li.description,
                "quantity": float(li.quantity),
                "unit_price": float(li.unit_price),
                "line_total": float(li.line_total)
            } for li in items]
        })

    po_list = [{
        "id": po.id,
        "document_id": po.document_id,
        "po_number": po.po_number,
        "supplier_name": po.supplier_name,
        "order_date": str(po.order_date) if po.order_date else None,
        "subtotal": float(po.subtotal),
        "tax_amount": float(po.tax_amount),
        "total_amount": float(po.total_amount),
        "currency": po.currency,
        "delivery_terms": po.delivery_terms,
        "line_items": po.line_items_json
    } for po in purchase_orders]

    cnt_list = [{
        "id": c.id,
        "document_id": c.document_id,
        "contract_number": c.contract_number,
        "title": c.title,
        "parties": c.parties,
        "effective_date": str(c.effective_date) if c.effective_date else None,
        "expiry_date": str(c.expiry_date) if c.expiry_date else None,
        "agreed_pricing": c.agreed_pricing_json,
        "payment_terms": c.payment_terms,
        "currency": c.currency
    } for c in contracts]

    cn_list = [{
        "id": cn.id,
        "document_id": cn.document_id,
        "credit_note_number": cn.credit_note_number,
        "invoice_reference": cn.invoice_reference,
        "amount_credited": float(cn.amount_credited),
        "currency": cn.currency
    } for cn in credit_notes]

    fields_list = [{
        "id": f.id,
        "document_id": f.document_id,
        "field_name": f.field_name,
        "field_value": f.field_value,
        "data_type": f.data_type,
        "page_number": f.page_number,
        "supporting_text": f.supporting_text,
        "confidence": float(f.confidence),
        "validation_status": f.validation_status
    } for f in provenance_records]

    return {
        "case_id": case_id,
        "invoices": inv_list,
        "purchase_orders": po_list,
        "contracts": cnt_list,
        "credit_notes": cn_list,
        "provenance_fields": fields_list
    }

@router.post("/documents/{document_id}/retry", status_code=status.HTTP_200_OK)
def retry_document_processing(document_id: str, db: Session = Depends(get_db)):
    """Retries document ingestion and classification idempotently."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    doc.ingestion_status = IngestionStatus.PARSED.value
    doc.failure_reason = None
    db.commit()

    return {"document_id": doc.id, "status": doc.ingestion_status, "message": "Document reset and queued for re-processing."}
