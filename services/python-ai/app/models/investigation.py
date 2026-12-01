from datetime import datetime
from sqlalchemy import Column, String, ForeignKey, Text, Boolean, JSON, DateTime
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel

class WorkflowStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    NEEDS_REVIEW = "NEEDS_REVIEW"

class ReviewTaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"

class InvestigationRun(BaseModel):
    __tablename__ = "investigation_runs"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), default=WorkflowStatus.PENDING.value, nullable=False)
    current_node = Column(String(100), default="INIT")
    state_payload = Column(JSON, default=dict)
    error_message = Column(Text, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    case = relationship("Case", back_populates="investigations")

class InvestigationReport(BaseModel):
    __tablename__ = "investigation_reports"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    run_id = Column(String(36), ForeignKey("investigation_runs.id", ondelete="SET NULL"), nullable=True)
    executive_summary = Column(Text, nullable=False)
    findings_summary = Column(Text, nullable=False)
    contractual_analysis = Column(Text, nullable=False)
    recommended_actions = Column(Text, nullable=False)
    requires_human_review = Column(Boolean, default=True)
    report_data_json = Column(JSON, default=dict)

    case = relationship("Case", back_populates="reports")

class ReviewTask(BaseModel):
    __tablename__ = "review_tasks"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_id = Column(String(36), ForeignKey("reconciliation_findings.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to = Column(String(255), default="FINANCE_ANALYST")
    status = Column(String(50), default=ReviewTaskStatus.PENDING.value, nullable=False)
    decision = Column(String(50), nullable=True) # APPROVE, REJECT, ESCALATE
    decision_rationale = Column(Text, nullable=True)
    decided_at = Column(DateTime, nullable=True)
