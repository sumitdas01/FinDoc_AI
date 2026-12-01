from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

class TenantBase(BaseModel):
    name: str
    slug: str

class TenantCreate(TenantBase):
    pass

class TenantResponse(TenantBase):
    id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CaseBase(BaseModel):
    title: str
    description: Optional[str] = None
    created_by: str = "analyst@findoc.local"

class CaseCreate(CaseBase):
    tenant_id: str

class CaseResponse(CaseBase):
    id: str
    tenant_id: str
    case_number: str
    status: str
    created_at: datetime
    updated_at: datetime
    document_count: Optional[int] = 0
    open_findings_count: Optional[int] = 0
    total_discrepancy_amount: Optional[float] = 0.0
    model_config = ConfigDict(from_attributes=True)
