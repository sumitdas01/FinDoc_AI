from decimal import Decimal
from sqlalchemy import Column, String, ForeignKey, Text, Numeric, Integer, Float, JSON
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel

class FindingSeverity(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class FindingStatus(str, enum.Enum):
    OPEN = "OPEN"
    UNDER_REVIEW = "UNDER_REVIEW"
    CONFIRMED = "CONFIRMED"
    DISMISSED = "DISMISSED"
    RESOLVED = "RESOLVED"

class ReconciliationFinding(BaseModel):
    __tablename__ = "reconciliation_findings"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_code = Column(String(100), nullable=False, index=True)
    rule_name = Column(String(255), nullable=False)
    rule_version = Column(String(20), default="1.0.0")
    severity = Column(String(50), default=FindingSeverity.MEDIUM.value, nullable=False)
    status = Column(String(50), default=FindingStatus.OPEN.value, nullable=False)
    
    expected_value = Column(String(255), nullable=True)
    observed_value = Column(String(255), nullable=True)
    discrepancy_amount = Column(Numeric(18, 4), default=Decimal("0.0000"))
    currency = Column(String(10), default="INR")
    
    calculation_explanation = Column(Text, nullable=False)
    human_notes = Column(Text, nullable=True)
    metadata_json = Column(JSON, default=dict)

    case = relationship("Case", back_populates="findings")
    evidence_references = relationship("EvidenceReference", back_populates="finding", cascade="all, delete-orphan")

class EvidenceReference(BaseModel):
    __tablename__ = "evidence_references"
    finding_id = Column(String(36), ForeignKey("reconciliation_findings.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    excerpt = Column(Text, nullable=False)
    relevance_score = Column(Float, default=1.0)
    source_clause = Column(String(255), nullable=True)

    finding = relationship("ReconciliationFinding", back_populates="evidence_references")
