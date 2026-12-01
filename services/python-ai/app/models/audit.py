from sqlalchemy import Column, String, ForeignKey, Text, Float, JSON
from app.models.base import BaseModel

class AuditEvent(BaseModel):
    __tablename__ = "audit_events"
    tenant_id = Column(String(36), nullable=False, index=True)
    actor_id = Column(String(255), nullable=False)
    action = Column(String(100), nullable=False) # DOCUMENT_UPLOAD, RECONCILIATION_RUN, HUMAN_APPROVAL
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(36), nullable=False)
    payload_json = Column(JSON, default=dict)

class ModelEvaluation(BaseModel):
    __tablename__ = "model_evaluations"
    dataset_name = Column(String(100), nullable=False)
    provider = Column(String(50), nullable=False) # jev, mock-jev, llm, rules
    sample_count = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=False)
    macro_f1 = Column(Float, nullable=False)
    latency_p95_ms = Column(Float, nullable=False)
    cost_per_doc_usd = Column(Float, default=0.0)
    confusion_matrix_json = Column(JSON, default=dict)
    per_class_metrics_json = Column(JSON, default=dict)
