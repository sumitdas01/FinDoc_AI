from decimal import Decimal
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class EvidenceReferenceResponse(BaseModel):
    document_id: str
    page_number: int
    excerpt: str
    relevance_score: float = 1.0
    source_clause: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class FindingResponse(BaseModel):
    id: str
    case_id: str
    rule_code: str
    rule_name: str
    rule_version: str
    severity: str
    status: str
    expected_value: Optional[str] = None
    observed_value: Optional[str] = None
    discrepancy_amount: Decimal
    currency: str
    calculation_explanation: str
    human_notes: Optional[str] = None
    evidence_references: List[EvidenceReferenceResponse] = Field(default_factory=list)
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ReconciliationResultSchema(BaseModel):
    case_id: str
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    total_discrepancy_amount: Decimal
    currency: str
    findings: List[FindingResponse]
