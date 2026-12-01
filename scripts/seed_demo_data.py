import os
import sys
from pathlib import Path

# Add python-ai service to path
SERVICE_DIR = Path(__file__).resolve().parent.parent / "services" / "python-ai"
sys.path.insert(0, str(SERVICE_DIR))

from app.database import SessionLocal, init_db
from app.models import Tenant, Case, Document, DocumentPage, Classification, IngestionStatus
from app.ingestion.validator import calculate_sha256
from app.ingestion.parser import DocumentParser
from app.classifiers import get_classifier

DATASETS_DIR = Path(__file__).resolve().parent.parent / "datasets"

def seed():
    init_db()
    db = SessionLocal()
    try:
        print("[*] Seeding FinDoc AI Demo Environment...")

        # 1. Tenant
        tenant = db.query(Tenant).filter(Tenant.slug == "fintech-global").first()
        if not tenant:
            tenant = Tenant(name="FinTech Global Corp", slug="fintech-global")
            db.add(tenant)
            db.commit()
            db.refresh(tenant)
            print(f"  [+] Tenant created: {tenant.name} ({tenant.id})")

        # 2. Case
        case = db.query(Case).filter(Case.case_number == "CASE-VGT-2026-01").first()
        if not case:
            case = Case(
                tenant_id=tenant.id,
                case_number="CASE-VGT-2026-01",
                title="Vertex Technologies Q3 Invoicing Review",
                description="Investigation into compute server procurement discrepancy (PO-2026-881 vs INV-2026-9942 vs MSA-VGT-2025-01)",
                created_by="lead_analyst@fintechglobal.com"
            )
            db.add(case)
            db.commit()
            db.refresh(case)
            print(f"  [+] Case created: {case.title} [{case.case_number}]")

        # 3. Ingest Sample Documents
        files_to_seed = [
            ("sample_supplier_invoice.pdf", "mock-jev"),
            ("sample_purchase_order.pdf", "mock-jev"),
            ("sample_master_contract.pdf", "mock-jev")
        ]

        # Auto-generate sample documents if not present on fresh deployment
        if any(not (DATASETS_DIR / f).exists() for f, _ in files_to_seed):
            print("  [*] Sample PDFs missing in datasets/. Generating fresh sample PDFs via ReportLab...")
            sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
            from scripts.generate_samples import generate_all
            generate_all()

        for filename, provider in files_to_seed:
            filepath = DATASETS_DIR / filename
            if not filepath.exists():
                print(f"  [!] Skipping {filename}: file not found in {DATASETS_DIR}")
                continue

            with open(filepath, "rb") as f:
                content = f.read()

            sha256 = calculate_sha256(content)
            existing = db.query(Document).filter(Document.case_id == case.id, Document.file_hash_sha256 == sha256).first()
            if existing:
                print(f"  [+] Document already exists: {filename} (SHA-256: {sha256[:8]}...)")
                continue

            pages, page_count = DocumentParser.parse_pdf_bytes(content)

            doc = Document(
                tenant_id=tenant.id,
                case_id=case.id,
                filename=filename,
                file_hash_sha256=sha256,
                mime_type="application/pdf",
                file_size_bytes=len(content),
                storage_path=str(filepath),
                page_count=page_count,
                ingestion_status=IngestionStatus.CLASSIFIED.value
            )
            db.add(doc)
            db.commit()
            db.refresh(doc)

            for p in pages:
                page_record = DocumentPage(
                    document_id=doc.id,
                    page_number=p.page_number,
                    text_content=p.text,
                    has_ocr=p.has_ocr,
                    metadata_json={"char_count": p.char_count}
                )
                db.add(page_record)

            # Classify
            combined_text = "\n".join([p.text for p in pages])
            classifier = get_classifier(provider)
            res = classifier.classify(combined_text, metadata={"filename": filename})

            class_record = Classification(
                document_id=doc.id,
                provider=res.provider,
                model_version=res.model_version,
                category=res.category,
                confidence=res.confidence,
                latency_ms=res.latency_ms,
                cost_usd=res.cost_usd,
                probabilities_json=res.probabilities,
                raw_response_json=res.details,
                is_mock=res.is_mock
            )
            db.add(class_record)
            db.commit()

            print(f"  [+] Ingested & Classified: {filename} -> '{res.category}' ({res.confidence*100:.1f}%) via {res.provider}")

        print("\n[+] Seed complete! FinDoc AI demo case ready for investigation.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
