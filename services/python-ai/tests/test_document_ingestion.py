import os
from pathlib import Path

DATASETS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "datasets"

def test_document_upload_and_deduplication(client):
    invoice_path = DATASETS_DIR / "sample_supplier_invoice.pdf"
    assert invoice_path.exists(), f"Sample invoice not found at {invoice_path}"

    # 1. Create a Case
    case_resp = client.post("/api/v1/cases", json={
        "tenant_id": "test-tenant-1",
        "title": "Ingestion Pipeline Test Case",
        "description": "Validating ingestion, deduplication, and classification",
        "created_by": "tester@findoc.local"
    })
    case_id = case_resp.json()["id"]

    # 2. Upload Invoice PDF
    with open(invoice_path, "rb") as f:
        pdf_bytes = f.read()

    upload_resp = client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("sample_supplier_invoice.pdf", pdf_bytes, "application/pdf")}
    )
    assert upload_resp.status_code == 201
    upload_data = upload_resp.json()
    doc_id = upload_data["document_id"]
    assert upload_data["is_duplicate"] is False
    assert upload_data["status"] == "CLASSIFIED"
    assert len(upload_data["sha256"]) == 64

    # 3. Test Idempotent Duplicate Detection
    dup_resp = client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("sample_supplier_invoice.pdf", pdf_bytes, "application/pdf")}
    )
    assert dup_resp.status_code == 201
    dup_data = dup_resp.json()
    assert dup_data["is_duplicate"] is True
    assert dup_data["document_id"] == doc_id
    assert "Duplicate document detected" in dup_data["message"]

    # 4. Verify Document and Classification Records
    doc_resp = client.get(f"/api/v1/documents/{doc_id}")
    assert doc_resp.status_code == 200
    doc_info = doc_resp.json()
    assert doc_info["page_count"] == 1
    assert doc_info["latest_classification"]["category"] == "Supplier invoice"
    assert doc_info["latest_classification"]["provider"] == "jev-simulated"
    assert doc_info["latest_classification"]["is_mock"] is True

    # 5. Verify Document Pages
    pages_resp = client.get(f"/api/v1/documents/{doc_id}/pages")
    assert pages_resp.status_code == 200
    pages = pages_resp.json()
    assert len(pages) == 1
    assert "INV-2026-9942" in pages[0]["text_content"]
    assert "High-Performance Compute Server Unit" in pages[0]["text_content"]
