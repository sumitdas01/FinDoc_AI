from decimal import Decimal
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Case, Document, DocumentPage, ReconciliationFinding, EvidenceReference
from app.schemas.reconciliation import FindingResponse, ReconciliationResultSchema, EvidenceReferenceResponse
from app.engine.reconciler import FinancialReconciliationEngine
from app.rag.chunker import StructureAwareChunker
from app.rag.vector_store import ChromaVectorStore
from app.rag.retriever import FinancialRetriever

router = APIRouter(tags=["Reconciliation & Retrieval"])

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    query: str
    has_evidence: bool
    answer: str
    citations: List[Dict[str, Any]]

@router.post("/cases/{case_id}/reconcile", response_model=ReconciliationResultSchema, status_code=status.HTTP_200_OK)
def reconcile_case_endpoint(case_id: str, db: Session = Depends(get_db)):
    """
    Executes the 10-rule deterministic financial reconciliation engine on the case.
    Matches PO, Invoice, and Contract, calculates exact decimal discrepancies,
    and returns auditable findings.
    """
    engine = FinancialReconciliationEngine()
    try:
        findings = engine.reconcile_case(case_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    critical = len([f for f in findings if f.severity == "CRITICAL"])
    high = len([f for f in findings if f.severity == "HIGH"])
    medium = len([f for f in findings if f.severity == "MEDIUM"])
    low = len([f for f in findings if f.severity == "LOW"])
    total_disc = sum([f.discrepancy_amount for f in findings])

    finding_responses = []
    for f in findings:
        ev_refs = db.query(EvidenceReference).filter(EvidenceReference.finding_id == f.id).all()
        finding_responses.append(FindingResponse(
            id=f.id,
            case_id=f.case_id,
            rule_code=f.rule_code,
            rule_name=f.rule_name,
            rule_version=f.rule_version,
            severity=f.severity,
            status=f.status,
            expected_value=f.expected_value,
            observed_value=f.observed_value,
            discrepancy_amount=f.discrepancy_amount,
            currency=f.currency,
            calculation_explanation=f.calculation_explanation,
            human_notes=f.human_notes,
            evidence_references=[EvidenceReferenceResponse(
                document_id=er.document_id,
                page_number=er.page_number,
                excerpt=er.excerpt,
                relevance_score=er.relevance_score,
                source_clause=er.source_clause
            ) for er in ev_refs],
            created_at=f.created_at
        ))

    return ReconciliationResultSchema(
        case_id=case_id,
        total_findings=len(findings),
        critical_count=critical,
        high_count=high,
        medium_count=medium,
        low_count=low,
        total_discrepancy_amount=total_disc,
        currency="INR",
        findings=finding_responses
    )

@router.get("/cases/{case_id}/findings", response_model=List[FindingResponse])
def get_case_findings(case_id: str, db: Session = Depends(get_db)):
    """Fetch all reconciliation discrepancy findings for a case."""
    findings = db.query(ReconciliationFinding).filter(ReconciliationFinding.case_id == case_id).all()
    results = []
    for f in findings:
        ev_refs = db.query(EvidenceReference).filter(EvidenceReference.finding_id == f.id).all()
        results.append(FindingResponse(
            id=f.id,
            case_id=f.case_id,
            rule_code=f.rule_code,
            rule_name=f.rule_name,
            rule_version=f.rule_version,
            severity=f.severity,
            status=f.status,
            expected_value=f.expected_value,
            observed_value=f.observed_value,
            discrepancy_amount=f.discrepancy_amount,
            currency=f.currency,
            calculation_explanation=f.calculation_explanation,
            human_notes=f.human_notes,
            evidence_references=[EvidenceReferenceResponse(
                document_id=er.document_id,
                page_number=er.page_number,
                excerpt=er.excerpt,
                relevance_score=er.relevance_score,
                source_clause=er.source_clause
            ) for er in ev_refs],
            created_at=f.created_at
        ))
    return results

@router.post("/cases/{case_id}/index", status_code=status.HTTP_200_OK)
def index_case_documents(case_id: str, db: Session = Depends(get_db)):
    """
    Chunks all document pages in the case and indexes them into ChromaDB.
    Preserves clause boundaries, tenant isolation, and page numbers.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    docs = db.query(Document).filter(Document.case_id == case_id).all()
    all_chunks = []

    for doc in docs:
        pages = db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).all()
        for p in pages:
            chunks = StructureAwareChunker.chunk_document_page(
                text=p.text_content,
                page_number=p.page_number,
                document_id=doc.id,
                case_id=case.id,
                tenant_id=case.tenant_id
            )
            all_chunks.extend(chunks)

    vector_store = ChromaVectorStore()
    vector_store.add_chunks(all_chunks)

    return {
        "case_id": case_id,
        "indexed_documents": len(docs),
        "total_chunks_indexed": len(all_chunks),
        "status": "INDEXED"
    }

@router.post("/cases/{case_id}/query", response_model=QueryResponse)
def query_case_documents(case_id: str, payload: QueryRequest, db: Session = Depends(get_db)):
    """
    Semantic RAG query over case documents.
    Returns page citations, clause references, and evidence grounded answers.
    """
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    retriever = FinancialRetriever()
    result = retriever.query_case_evidence(
        tenant_id=case.tenant_id,
        case_id=case.id,
        query=payload.query
    )

    return QueryResponse(
        query=result["query"],
        has_evidence=result["has_evidence"],
        answer=result["answer"],
        citations=result["citations"]
    )
