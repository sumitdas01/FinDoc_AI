from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict

class ClassificationResult(BaseModel):
    category: str
    confidence: float
    provider: str # jev, mock-jev, llm, rules
    model_version: str
    latency_ms: float
    cost_usd: float = 0.0
    probabilities: Dict[str, float] = Field(default_factory=dict)
    is_mock: bool = False
    details: Dict[str, Any] = Field(default_factory=dict)

class DocumentPageResponse(BaseModel):
    id: str
    page_number: int
    text_content: str
    has_ocr: bool
    model_config = ConfigDict(from_attributes=True)

class DocumentResponse(BaseModel):
    id: str
    case_id: str
    tenant_id: str
    filename: str
    file_hash_sha256: str
    mime_type: str
    file_size_bytes: int
    page_count: int
    ingestion_status: str
    failure_reason: Optional[str] = None
    created_at: datetime
    latest_classification: Optional[ClassificationResult] = None
    model_config = ConfigDict(from_attributes=True)

class IngestionResponse(BaseModel):
    document_id: str
    filename: str
    sha256: str
    page_count: int
    status: str
    is_duplicate: bool = False
    message: str
