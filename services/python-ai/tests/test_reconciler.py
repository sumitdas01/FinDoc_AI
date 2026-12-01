from decimal import Decimal
from app.engine.rules import (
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

def test_rule_po_price_mismatch():
    # Scenario from prompt: Invoiced unit price ₹1,200 vs PO unit price ₹1,000 across 100 units
    po_items = [{"description": "Compute Server", "unit_price": 1000.0, "quantity": 100.0}]
    finding = check_po_unit_price(
        inv_item_desc="Compute Server",
        inv_unit_price=Decimal("1200.00"),
        inv_qty=Decimal("100.00"),
        po_items=po_items,
        document_id="doc_inv_1"
    )
    assert finding is not None
    assert finding.rule_code == "RULE_PO_PRICE_MISMATCH"
    assert finding.severity == "CRITICAL"
    assert finding.discrepancy_amount == Decimal("20000.00")
    assert "pre-tax variance: INR 20000.00" in finding.calculation_explanation

def test_rule_contract_price_breach():
    agreed_pricing = {"Compute Server": 1000.0}
    finding = check_contract_pricing(
        inv_item_desc="Compute Server",
        inv_unit_price=Decimal("1200.00"),
        inv_qty=Decimal("100.00"),
        agreed_pricing=agreed_pricing,
        contract_doc_id="doc_cnt_1"
    )
    assert finding is not None
    assert finding.rule_code == "RULE_CONTRACT_PRICE_MISMATCH"
    assert finding.discrepancy_amount == Decimal("20000.00")
    assert finding.severity == "CRITICAL"

def test_rule_quantity_tolerance():
    # PO quantity: 100 units, allowable 5% tolerance max = 105. Invoiced: 110.
    finding = check_quantity_tolerance(
        inv_qty=Decimal("110.00"),
        po_qty=Decimal("100.00"),
        tolerance_pct=Decimal("0.05")
    )
    assert finding is not None
    assert finding.rule_code == "RULE_QUANTITY_MISMATCH"
    assert finding.discrepancy_amount == Decimal("10.00")

def test_rule_subtotal_arithmetic():
    class MockLineItem:
        def __init__(self, qty, price):
            self.quantity = Decimal(str(qty))
            self.unit_price = Decimal(str(price))

    items = [MockLineItem(10, 100), MockLineItem(5, 200)] # Expected = 2000
    stated_subtotal = Decimal("2500.00") # Wrong stated subtotal
    finding = check_subtotal_arithmetic(items, stated_subtotal)
    assert finding is not None
    assert finding.rule_code == "RULE_SUBTOTAL_ARITHMETIC"
    assert finding.discrepancy_amount == Decimal("500.00")

def test_rule_total_arithmetic():
    subtotal = Decimal("10000.00")
    tax = Decimal("1800.00")
    stated_total = Decimal("12500.00") # Should be 11800.00
    finding = check_total_arithmetic(subtotal, tax, stated_total)
    assert finding is not None
    assert finding.rule_code == "RULE_TOTAL_ARITHMETIC"
    assert finding.discrepancy_amount == Decimal("700.00")

def test_rule_tax_arithmetic():
    subtotal = Decimal("10000.00")
    tax_rate = Decimal("18.00")
    stated_tax = Decimal("2400.00") # Should be 1800.00
    finding = check_tax_arithmetic(subtotal, tax_rate, stated_tax)
    assert finding is not None
    assert finding.rule_code == "RULE_TAX_CALCULATION"
    assert finding.discrepancy_amount == Decimal("600.00")

def test_rule_missing_po():
    finding = check_missing_po(po_reference="PO-UNKNOWN-99", available_pos=["PO-2026-881"])
    assert finding is not None
    assert finding.rule_code == "RULE_UNRECOGNIZED_PO"

def test_rule_duplicate_invoice():
    invoices = [
        {"invoice_number": "INV-101", "supplier_name": "Vertex"},
        {"invoice_number": "INV-101", "supplier_name": "Vertex"}
    ]
    finding = check_duplicate_invoice("INV-101", "Vertex", invoices)
    assert finding is not None
    assert finding.rule_code == "RULE_DUPLICATE_INVOICE"

def test_rule_credit_note_excess():
    known_invoices = {"INV-101": Decimal("10000.00")}
    finding = check_credit_note_validity(
        cn_number="CN-01",
        invoice_ref="INV-101",
        amount_credited=Decimal("12000.00"),
        known_invoices=known_invoices
    )
    assert finding is not None
    assert finding.rule_code == "RULE_CREDIT_NOTE_EXCESS"
    assert finding.discrepancy_amount == Decimal("2000.00")

def test_rule_currency_discord():
    finding = check_currency_concordance(inv_currency="USD", po_currency="INR")
    assert finding is not None
    assert finding.rule_code == "RULE_CURRENCY_DISCORD"

def test_reconciliation_api_end_to_end(client):
    # 1. Create a Case
    c_resp = client.post("/api/v1/cases", json={
        "tenant_id": "test-tenant-recon",
        "title": "Full Reconciliation Integration Test",
        "created_by": "tester@findoc.local"
    })
    case_id = c_resp.json()["id"]

    # 2. Upload Invoice with PO Ref
    invoice_content = b"""
    TAX INVOICE
    Vertex Global Technologies Pvt Ltd
    Invoice #: INV-2026-9942
    PO Ref: PO-2026-881
    # Item Description Qty Unit Price Tax Rate Total
    1 High-Performance Compute Server Unit 100 1,200.00 18.0% 120,000.00
    Subtotal: INR 120,000.00
    GST Tax (18%): INR 21,600.00
    Total Payable: INR 141,600.00
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("invoice.txt", invoice_content, "text/plain")}
    )

    # 3. Upload Matching PO with lower price
    po_content = b"""
    PURCHASE ORDER
    PO Number: PO-2026-881
    VENDOR: Vertex Global Technologies Pvt Ltd
    # Item Description Agreed Qty Agreed Unit Price Total (INR)
    1 High-Performance Compute Server Unit 100 INR 1,000.00 INR 100,000.00
    Agreed Subtotal: INR 100,000.00
    Total Authorized: INR 118,000.00
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("po.txt", po_content, "text/plain")}
    )

    # 4. Trigger Structured Extraction
    client.post(f"/api/v1/cases/{case_id}/extract")

    # 5. Trigger Deterministic Reconciliation
    recon_resp = client.post(f"/api/v1/cases/{case_id}/reconcile")
    assert recon_resp.status_code == 200
    recon_data = recon_resp.json()

    assert recon_data["total_findings"] >= 1
    assert recon_data["critical_count"] >= 1
    # Verify the ₹20,000.00 discrepancy is accurately calculated!
    assert float(recon_data["total_discrepancy_amount"]) == 20000.0
    
    # 6. Fetch Findings via GET endpoint
    findings_resp = client.get(f"/api/v1/cases/{case_id}/findings")
    assert findings_resp.status_code == 200
    findings = findings_resp.json()
    assert len(findings) >= 1
    assert findings[0]["rule_code"] == "RULE_PO_PRICE_MISMATCH"
    assert float(findings[0]["discrepancy_amount"]) == 20000.0
    assert len(findings[0]["evidence_references"]) >= 1
