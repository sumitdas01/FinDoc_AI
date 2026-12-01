from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class InvestigationRequest(BaseModel):
    case_id: str
    focus_areas: Optional[List[str]] = Field(default_factory=lambda: ["pricing", "arithmetic", "tax", "terms"])

class InvestigationReportResponse(BaseModel):
    id: str
    case_id: str
    run_id: Optional[str] = None
    executive_summary: str
    findings_summary: str
    contractual_analysis: str
    recommended_actions: str
    requires_human_review: bool
    generated_at: datetime
    report_data: Dict[str, Any] = Field(default_factory=dict)
    model_config = ConfigDict(from_attributes=True)

class ModelEvaluationResponse(BaseModel):
    id: str
    dataset_name: str
    provider: str
    sample_count: float
    accuracy: float
    macro_f1: float
    latency_p95_ms: float
    cost_per_doc_usd: float
    confusion_matrix: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    per_class_metrics: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    run_at: datetime
    model_config = ConfigDict(from_attributes=True)
