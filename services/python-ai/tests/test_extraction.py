from decimal import Decimal
from app.extraction.extractor import FinancialExtractor
from app.extraction.normalizer import normalize_currency_decimal, parse_financial_date

def test_normalize_currency_decimal():
    assert normalize_currency_decimal("INR 1,200.00") == Decimal("1200.0000")
    assert normalize_currency_decimal("₹ 1,00,000.50") == Decimal("100000.5000")
    assert normalize_currency_decimal("$ 550.25") == Decimal("550.2500")
    assert normalize_currency_decimal(1000) == Decimal("1000.0000")
    assert normalize_currency_decimal(None) == Decimal("0.0000")

def test_parse_financial_date():
    assert str(parse_financial_date("2026-10-02")) == "2026-10-02"
    assert str(parse_financial_date("15/09/2026")) == "2026-09-15"
    assert parse_financial_date("invalid-date") is None

def test_extract_invoice():
    sample_text = """
    TAX INVOICE
    Vertex Global Technologies Pvt Ltd
    Invoice #: INV-2026-9942
    Date: 2026-10-02
    Due Date: 2026-11-01
    PO Ref: PO-2026-881

    # Item Description Qty Unit Price Tax Rate Total
    1 High-Performance Compute Server Unit 100 1,200.00 18.0% 120,000.00

    Subtotal: INR 120,000.00
    GST Tax (18%): INR 21,600.00
    Total Payable: INR 141,600.00
    Payment Terms: Net 30 Days from invoice receipt.
    """
    inv_schema, provenance = FinancialExtractor.extract_invoice([(1, sample_text)])
    
    assert inv_schema.invoice_number == "INV-2026-9942"
    assert inv_schema.po_reference == "PO-2026-881"
    assert inv_schema.subtotal == Decimal("120000.0000")
    assert inv_schema.total_payable == Decimal("141600.0000")
    assert len(inv_schema.line_items) == 1
    assert inv_schema.line_items[0].quantity == Decimal("100.0000")
    assert inv_schema.line_items[0].unit_price == Decimal("1200.0000")
    assert len(provenance) > 0

def test_extract_purchase_order():
    sample_text = """
    PURCHASE ORDER
    PO Number: PO-2026-881
    Order Date: 2026-09-15
    VENDOR:
    Vertex Global Technologies Pvt Ltd

    # Item Description Agreed Qty Agreed Unit Price Total (INR)
    1 High-Performance Compute Server Unit 100 INR 1,000.00 INR 100,000.00

    Agreed Subtotal: INR 100,000.00
    Applicable Tax (18%): INR 18,000.00
    Total Authorized: INR 118,000.00
    """
    po_schema, provenance = FinancialExtractor.extract_purchase_order([(1, sample_text)])
    
    assert po_schema.po_number == "PO-2026-881"
    assert po_schema.subtotal == Decimal("100000.0000")
    assert po_schema.total_amount == Decimal("118000.0000")
    assert len(po_schema.line_items) == 1
    assert po_schema.line_items[0]["unit_price"] == 1000.0

def test_extract_contract():
    sample_text = """
    MASTER HARDWARE & SERVICES AGREEMENT
    Contract Identifier: MSA-VGT-2025-01
    2.1 Agreed Unit Pricing: For all procurement orders placed within the term, Supplier covenants that
        the unit price for High-Performance Compute Server Unit shall be fixed at strictly INR 1,000.00 per unit.
    """
    cnt_schema, provenance = FinancialExtractor.extract_contract([(1, sample_text)])
    
    assert cnt_schema.contract_number == "MSA-VGT-2025-01"
    assert "High-Performance Compute Server Unit" in cnt_schema.agreed_pricing
    assert cnt_schema.agreed_pricing["High-Performance Compute Server Unit"] == Decimal("1000.0000")

def test_extract_case_api(client):
    # 1. Create a Case
    c_resp = client.post("/api/v1/cases", json={
        "tenant_id": "test-tenant-extract",
        "title": "Extraction Test Case",
        "created_by": "tester@findoc.local"
    })
    case_id = c_resp.json()["id"]

    # 2. Upload Invoice Text File
    invoice_content = b"""
    TAX INVOICE
    Vertex Global Technologies Pvt Ltd
    Invoice #: INV-9942
    PO Ref: PO-881
    1 Compute Server 100 1,200.00 18.0% 120,000.00
    Subtotal: INR 120,000.00
    Total Payable: INR 141,600.00
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("invoice.txt", invoice_content, "text/plain")}
    )

    # 3. Trigger Extraction
    ext_resp = client.post(f"/api/v1/cases/{case_id}/extract")
    assert ext_resp.status_code == 200
    ext_data = ext_resp.json()
    assert ext_data["processed_documents"] == 1

    # 4. Fetch Extracted Entities & Provenance
    get_resp = client.get(f"/api/v1/cases/{case_id}/extracted")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert len(data["invoices"]) == 1
    assert data["invoices"][0]["invoice_number"] == "INV-9942"
    assert data["invoices"][0]["subtotal"] == 120000.0
    assert len(data["provenance_fields"]) > 0
