from sqlalchemy import Column, String, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel

class CaseStatus(str, enum.Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RECONCILED = "RECONCILED"
    UNDER_REVIEW = "UNDER_REVIEW"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"

class Tenant(BaseModel):
    __tablename__ = "tenants"
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)
    
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="tenant", cascade="all, delete-orphan")

class User(BaseModel):
    __tablename__ = "users"
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="ANALYST") # ADMIN, ANALYST, REVIEWER
    
    tenant = relationship("Tenant", back_populates="users")

class Case(BaseModel):
    __tablename__ = "cases"
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    case_number = Column(String(100), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default=CaseStatus.OPEN.value, nullable=False)
    created_by = Column(String(255), nullable=False)
    
    tenant = relationship("Tenant", back_populates="cases")
    documents = relationship("Document", back_populates="case", cascade="all, delete-orphan")
    findings = relationship("ReconciliationFinding", back_populates="case", cascade="all, delete-orphan")
    investigations = relationship("InvestigationRun", back_populates="case", cascade="all, delete-orphan")
    reports = relationship("InvestigationReport", back_populates="case", cascade="all, delete-orphan")
