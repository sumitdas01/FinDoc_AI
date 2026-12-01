import os
import shutil
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import settings
from app.models import Document, DocumentPage, Classification, Case, IngestionStatus
from app.schemas.document import DocumentResponse, DocumentPageResponse, IngestionResponse, ClassificationResult
from app.ingestion.validator import calculate_sha256, validate_uploaded_file
from app.ingestion.parser import DocumentParser
from app.classifiers import get_classifier

router = APIRouter(tags=["Documents"])

@router.post("/cases/{case_id}/documents", response_model=IngestionResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    case_id: str,
    file: UploadFile = File(...),
    classifier_provider: Optional[str] = Query(None, description="Classifier to use: mock-jev, jev, rules, llm"),
    db: Session = Depends(get_db)
):
    """
    Ingest a financial document into a case.
    Performs SHA-256 deduplication, page-aware text parsing, and classification.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    content = await file.read()
    validate_uploaded_file(file, content)

    # 1. Compute SHA-256 hash for idempotent duplicate prevention
    file_hash = calculate_sha256(content)
    existing_doc = db.query(Document).filter(
        Document.case_id == case_id,
        Document.file_hash_sha256 == file_hash
    ).first()

    if existing_doc:
        return IngestionResponse(
            document_id=existing_doc.id,
            filename=existing_doc.filename,
            sha256=file_hash,
            page_count=existing_doc.page_count,
            status=existing_doc.ingestion_status,
            is_duplicate=True,
            message=f"Duplicate document detected (identical SHA-256: {file_hash[:8]}...). Reusing existing record."
        )

    # 2. Persist file to local object storage
    file_ext = Path(file.filename).suffix.lower()
    case_storage_dir = settings.STORAGE_DIR / case_id
    case_storage_dir.mkdir(parents=True, exist_ok=True)
    saved_path = case_storage_dir / f"{file_hash[:16]}_{file.filename}"
    with open(saved_path, "wb") as f:
        f.write(content)

    # 3. Create document record
    document = Document(
        tenant_id=case.tenant_id,
        case_id=case.id,
        filename=file.filename,
        file_hash_sha256=file_hash,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(content),
        storage_path=str(saved_path),
        ingestion_status=IngestionStatus.PARSING.value
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # 4. Parse pages
    try:
        if file_ext == ".pdf":
            pages, page_count = DocumentParser.parse_pdf_bytes(content)
        elif file_ext in [".png", ".jpg", ".jpeg"]:
            pages, page_count = DocumentParser.parse_image_bytes(content, filename=file.filename or "image")
        else:
            pages, page_count = DocumentParser.parse_text_bytes(content)
        
        document.page_count = page_count
        document.ingestion_status = IngestionStatus.PARSED.value

        for p in pages:
            doc_page = DocumentPage(
                document_id=document.id,
                page_number=p.page_number,
                text_content=p.text,
                has_ocr=p.has_ocr,
                metadata_json={"char_count": p.char_count}
            )
            db.add(doc_page)
        db.commit()
    except Exception as e:
        document.ingestion_status = IngestionStatus.FAILED.value
        document.failure_reason = str(e)
        db.commit()
        raise HTTPException(status_code=422, detail=f"Failed to parse document: {str(e)}")

    # 5. Run Classification
    document.ingestion_status = IngestionStatus.CLASSIFYING.value
    db.commit()

    combined_text = "\n".join([p.text for p in pages[:3]]) # Classify based on initial pages
    classifier = get_classifier(classifier_provider)
    result: ClassificationResult = classifier.classify(combined_text, metadata={"filename": file.filename})

    classification_record = Classification(
        document_id=document.id,
        provider=result.provider,
        model_version=result.model_version,
        category=result.category,
        confidence=result.confidence,
        latency_ms=result.latency_ms,
        cost_usd=result.cost_usd,
        probabilities_json=result.probabilities,
        raw_response_json=result.details,
        is_mock=result.is_mock
    )
    db.add(classification_record)
    document.ingestion_status = IngestionStatus.CLASSIFIED.value
    db.commit()

    return IngestionResponse(
        document_id=document.id,
        filename=document.filename,
        sha256=file_hash,
        page_count=document.page_count,
        status=document.ingestion_status,
        is_duplicate=False,
        message=f"Document parsed successfully. Classified as '{result.category}' using {result.provider} (Confidence: {result.confidence * 100:.1f}%)."
    )

@router.get("/cases/{case_id}/documents", response_model=List[DocumentResponse])
def list_case_documents(case_id: str, db: Session = Depends(get_db)):
    """List all documents associated with a case with their latest classification."""
    docs = db.query(Document).filter(Document.case_id == case_id).all()
    results = []
    for d in docs:
        latest_c = db.query(Classification).filter(Classification.document_id == d.id).order_by(Classification.created_at.desc()).first()
        classification_result = None
        if latest_c:
            classification_result = ClassificationResult(
                category=latest_c.category,
                confidence=latest_c.confidence,
                provider=latest_c.provider,
                model_version=latest_c.model_version,
                latency_ms=latest_c.latency_ms,
                cost_usd=latest_c.cost_usd,
                probabilities=latest_c.probabilities_json or {},
                is_mock=latest_c.is_mock,
                details=latest_c.raw_response_json or {}
            )
        results.append(DocumentResponse(
            id=d.id,
            case_id=d.case_id,
            tenant_id=d.tenant_id,
            filename=d.filename,
            file_hash_sha256=d.file_hash_sha256,
            mime_type=d.mime_type,
            file_size_bytes=d.file_size_bytes,
            page_count=d.page_count,
            ingestion_status=d.ingestion_status,
            failure_reason=d.failure_reason,
            created_at=d.created_at,
            latest_classification=classification_result
        ))
    return results

@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):
    """Fetch details of a single document."""
    d = db.query(Document).filter(Document.id == document_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found.")

    latest_c = db.query(Classification).filter(Classification.document_id == d.id).order_by(Classification.created_at.desc()).first()
    classification_result = None
    if latest_c:
        classification_result = ClassificationResult(
            category=latest_c.category,
            confidence=latest_c.confidence,
            provider=latest_c.provider,
            model_version=latest_c.model_version,
            latency_ms=latest_c.latency_ms,
            cost_usd=latest_c.cost_usd,
            probabilities=latest_c.probabilities_json or {},
            is_mock=latest_c.is_mock,
            details=latest_c.raw_response_json or {}
        )

    return DocumentResponse(
        id=d.id,
        case_id=d.case_id,
        tenant_id=d.tenant_id,
        filename=d.filename,
        file_hash_sha256=d.file_hash_sha256,
        mime_type=d.mime_type,
        file_size_bytes=d.file_size_bytes,
        page_count=d.page_count,
        ingestion_status=d.ingestion_status,
        failure_reason=d.failure_reason,
        created_at=d.created_at,
        latest_classification=classification_result
    )

@router.get("/documents/{document_id}/pages", response_model=List[DocumentPageResponse])
def get_document_pages(document_id: str, db: Session = Depends(get_db)):
    """Fetch all pages with text content for a document."""
    pages = db.query(DocumentPage).filter(DocumentPage.document_id == document_id).order_by(DocumentPage.page_number.asc()).all()
    return pages
