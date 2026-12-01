from app.classifiers import MockJevClassifier, RulesBaselineClassifier, LLMClassifier, TAXONOMY
from app.models.document import DocumentCategory

def test_mock_jev_classifier_invoice():
    classifier = MockJevClassifier()
    invoice_text = "TAX INVOICE Invoice No: INV-101 Bill To: Tech Corp Due Date: 2026-11-01 Total Payable: INR 50,000"
    result = classifier.classify(invoice_text)
    
    assert result.category == DocumentCategory.SUPPLIER_INVOICE.value
    assert result.provider == "jev-simulated"
    assert result.is_mock is True
    assert result.confidence > 0.5
    assert result.category in TAXONOMY

def test_mock_jev_classifier_po():
    classifier = MockJevClassifier()
    po_text = "PURCHASE ORDER PO Number: PO-889 Vendor Code: 1234 Order Date: 2026-09-01 Agreed Total: 100,000"
    result = classifier.classify(po_text)
    
    assert result.category == DocumentCategory.PURCHASE_ORDER.value
    assert result.provider == "jev-simulated"
    assert result.is_mock is True

def test_rules_baseline_classifier():
    classifier = RulesBaselineClassifier()
    contract_text = "MASTER SERVICES AGREEMENT dated January 1, 2025 by and between Buyer and Supplier."
    result = classifier.classify(contract_text)
    
    assert result.category == DocumentCategory.CONTRACT_AGREEMENT.value
    assert result.provider == "rules-baseline"
    assert result.is_mock is False
    assert result.latency_ms > 0

def test_llm_classifier():
    classifier = LLMClassifier()
    credit_note_text = "CREDIT NOTE Credit Memo: CN-991 Amount Credited: INR 12,000 Invoice Ref: INV-101"
    result = classifier.classify(credit_note_text)
    
    assert result.category == DocumentCategory.CREDIT_NOTE.value
    assert result.provider in ("llm", "llm-simulated")
    assert isinstance(result.is_mock, bool)
