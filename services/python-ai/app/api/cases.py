import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import Case, Tenant, Document, ReconciliationFinding
from app.schemas.case import CaseCreate, CaseResponse, TenantCreate, TenantResponse

router = APIRouter(prefix="/cases", tags=["Cases"])

@router.post("/tenants", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
def create_tenant(tenant_in: TenantCreate, db: Session = Depends(get_db)):
    """Create a new tenant workspace."""
    existing = db.query(Tenant).filter(Tenant.slug == tenant_in.slug).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tenant with this slug already exists.")
    
    tenant = Tenant(name=tenant_in.name, slug=tenant_in.slug)
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant

@router.get("/tenants", response_model=List[TenantResponse])
def list_tenants(db: Session = Depends(get_db)):
    """List all tenant workspaces."""
    return db.query(Tenant).all()

@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def create_case(case_in: CaseCreate, db: Session = Depends(get_db)):
    """Create a new financial investigation case."""
    tenant = db.query(Tenant).filter(Tenant.id == case_in.tenant_id).first()
    if not tenant:
        unique_slug = f"tenant-{case_in.tenant_id.lower().replace(' ', '-')}"[:50]
        existing_by_slug = db.query(Tenant).filter(Tenant.slug == unique_slug).first()
        if existing_by_slug:
            tenant = existing_by_slug
        else:
            tenant = Tenant(id=case_in.tenant_id, name=f"Tenant {case_in.tenant_id}", slug=unique_slug)
            db.add(tenant)
            db.commit()
            db.refresh(tenant)

    case_number = f"CASE-{uuid.uuid4().hex[:8].upper()}"
    new_case = Case(
        tenant_id=tenant.id,
        case_number=case_number,
        title=case_in.title,
        description=case_in.description,
        created_by=case_in.created_by
    )
    db.add(new_case)
    db.commit()
    db.refresh(new_case)

    return CaseResponse(
        id=new_case.id,
        tenant_id=new_case.tenant_id,
        case_number=new_case.case_number,
        title=new_case.title,
        description=new_case.description,
        status=new_case.status,
        created_by=new_case.created_by,
        created_at=new_case.created_at,
        updated_at=new_case.updated_at,
        document_count=0,
        open_findings_count=0,
        total_discrepancy_amount=0.0
    )

@router.get("", response_model=List[CaseResponse])
def list_cases(tenant_id: str = None, db: Session = Depends(get_db)):
    """List financial investigation cases, optionally filtered by tenant."""
    query = db.query(Case)
    if tenant_id:
        query = query.filter(Case.tenant_id == tenant_id)
    cases = query.order_by(Case.created_at.desc()).all()
    
    results = []
    for c in cases:
        doc_count = db.query(func.count(Document.id)).filter(Document.case_id == c.id).scalar() or 0
        findings = db.query(ReconciliationFinding).filter(ReconciliationFinding.case_id == c.id).all()
        open_count = len([f for f in findings if f.status in ["OPEN", "UNDER_REVIEW"]])
        total_disc = sum([float(f.discrepancy_amount) for f in findings])
        
        results.append(CaseResponse(
            id=c.id,
            tenant_id=c.tenant_id,
            case_number=c.case_number,
            title=c.title,
            description=c.description,
            status=c.status,
            created_by=c.created_by,
            created_at=c.created_at,
            updated_at=c.updated_at,
            document_count=doc_count,
            open_findings_count=open_count,
            total_discrepancy_amount=total_disc
        ))
    return results

@router.get("/{case_id}", response_model=CaseResponse)
def get_case(case_id: str, db: Session = Depends(get_db)):
    """Fetch details for a specific case."""
    c = db.query(Case).filter(Case.id == case_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Case not found.")

    doc_count = db.query(func.count(Document.id)).filter(Document.case_id == c.id).scalar() or 0
    findings = db.query(ReconciliationFinding).filter(ReconciliationFinding.case_id == c.id).all()
    open_count = len([f for f in findings if f.status in ["OPEN", "UNDER_REVIEW"]])
    total_disc = sum([float(f.discrepancy_amount) for f in findings])

    return CaseResponse(
        id=c.id,
        tenant_id=c.tenant_id,
        case_number=c.case_number,
        title=c.title,
        description=c.description,
        status=c.status,
        created_by=c.created_by,
        created_at=c.created_at,
        updated_at=c.updated_at,
        document_count=doc_count,
        open_findings_count=open_count,
        total_discrepancy_amount=total_disc
    )
