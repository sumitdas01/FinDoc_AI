from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Document, DocumentPage, Classification, Case
from app.schemas.document import ClassificationResult
from app.classifiers import get_classifier

router = APIRouter(prefix="/cases", tags=["Classification"])

@router.post("/{case_id}/classify", response_model=List[ClassificationResult])
def classify_case_documents(
    case_id: str,
    provider: Optional[str] = Query("mock-jev", description="Classifier provider: mock-jev, jev, rules, llm"),
    db: Session = Depends(get_db)
):
    """
    Triggers classification for all documents in a case using the chosen provider.
    Enables benchmarking Jev vs LLM vs Rules baselines on identical case data.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    docs = db.query(Document).filter(Document.case_id == case_id).all()
    if not docs:
        raise HTTPException(status_code=400, detail="No documents found in this case to classify.")

    classifier = get_classifier(provider)
    results: List[ClassificationResult] = []

    for doc in docs:
        pages = db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).order_by(DocumentPage.page_number.asc()).all()
        combined_text = "\n".join([p.text_content for p in pages[:3]])
        
        result = classifier.classify(combined_text, metadata={"filename": doc.filename, "document_id": doc.id})
        
        classification_record = Classification(
            document_id=doc.id,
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
        results.append(result)

    db.commit()
    return results
