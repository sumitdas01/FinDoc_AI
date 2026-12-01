from sqlalchemy import Column, String, Integer, ForeignKey, Text, Float, Boolean, JSON
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel

class IngestionStatus(str, enum.Enum):
    PENDING = "PENDING"
    PARSING = "PARSING"
    PARSED = "PARSED"
    CLASSIFYING = "CLASSIFYING"
    CLASSIFIED = "CLASSIFIED"
    EXTRACTING = "EXTRACTING"
    EXTRACTED = "EXTRACTED"
    INDEXED = "INDEXED"
    FAILED = "FAILED"

class DocumentCategory(str, enum.Enum):
    SUPPLIER_INVOICE = "Supplier invoice"
    PURCHASE_ORDER = "Purchase order"
    CONTRACT_AGREEMENT = "Contract or agreement"
    CREDIT_NOTE = "Credit note"
    PAYMENT_RECEIPT = "Payment receipt"
    BANK_STATEMENT = "Bank statement"
    TAX_DOCUMENT = "Tax document"
    DELIVERY_NOTE = "Delivery or goods-received note"
    OTHER = "Other"
    UNKNOWN = "Unknown or insufficient evidence"

class Document(BaseModel):
    __tablename__ = "documents"
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_hash_sha256 = Column(String(64), nullable=False, index=True)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    storage_path = Column(String(500), nullable=False)
    page_count = Column(Integer, default=1)
    ingestion_status = Column(String(50), default=IngestionStatus.PENDING.value, nullable=False)
    failure_reason = Column(Text, nullable=True)
    
    case = relationship("Case", back_populates="documents")
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
    classifications = relationship("Classification", back_populates="document", cascade="all, delete-orphan")
    extracted_fields = relationship("ExtractedField", back_populates="document", cascade="all, delete-orphan")

class DocumentPage(BaseModel):
    __tablename__ = "document_pages"
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    text_content = Column(Text, nullable=False)
    has_ocr = Column(Boolean, default=False)
    metadata_json = Column(JSON, default=dict)

    document = relationship("Document", back_populates="pages")

class Classification(BaseModel):
    __tablename__ = "classifications"
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(50), nullable=False) # jev, mock-jev, llm, rules
    model_version = Column(String(100), nullable=False)
    category = Column(String(100), nullable=False)
    confidence = Column(Float, nullable=False)
    latency_ms = Column(Float, nullable=False)
    cost_usd = Column(Float, default=0.0)
    probabilities_json = Column(JSON, default=dict)
    raw_response_json = Column(JSON, default=dict)
    is_mock = Column(Boolean, default=False)
    
    document = relationship("Document", back_populates="classifications")
