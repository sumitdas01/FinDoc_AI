from decimal import Decimal
from sqlalchemy import Column, String, Integer, ForeignKey, Text, Numeric, Date, Boolean, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class ExtractedField(BaseModel):
    __tablename__ = "extracted_fields"
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    field_name = Column(String(100), nullable=False)
    field_value = Column(Text, nullable=False)
    data_type = Column(String(50), default="string") # string, decimal, date, int
    page_number = Column(Integer, nullable=False)
    supporting_text = Column(Text, nullable=True)
    bounding_box_json = Column(JSON, default=dict)
    confidence = Column(Numeric(5, 4), default=Decimal("1.0000"))
    extraction_method = Column(String(50), default="structured_pydantic")
    is_verified = Column(Boolean, default=True)
    validation_status = Column(String(50), default="VALID") # VALID, AMBIGUOUS, UNVERIFIED

    document = relationship("Document", back_populates="extracted_fields")

class Invoice(BaseModel):
    __tablename__ = "invoices"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True)
    supplier_name = Column(String(255), nullable=False)
    supplier_id = Column(String(100), nullable=True)
    invoice_number = Column(String(100), nullable=False, index=True)
    invoice_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    po_reference = Column(String(100), nullable=True, index=True)
    currency = Column(String(10), default="INR")
    subtotal = Column(Numeric(18, 4), nullable=False)
    tax_rate = Column(Numeric(5, 2), default=Decimal("0.00"))
    tax_amount = Column(Numeric(18, 4), default=Decimal("0.00"))
    total_payable = Column(Numeric(18, 4), nullable=False)
    payment_terms = Column(String(255), nullable=True)

    line_items = relationship("InvoiceLineItem", back_populates="invoice", cascade="all, delete-orphan")

class InvoiceLineItem(BaseModel):
    __tablename__ = "invoice_line_items"
    invoice_id = Column(String(36), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    line_number = Column(Integer, default=1)
    description = Column(String(255), nullable=False)
    item_code = Column(String(100), nullable=True)
    quantity = Column(Numeric(18, 4), nullable=False)
    unit_price = Column(Numeric(18, 4), nullable=False)
    discount = Column(Numeric(18, 4), default=Decimal("0.00"))
    tax_rate = Column(Numeric(5, 2), default=Decimal("0.00"))
    line_total = Column(Numeric(18, 4), nullable=False)

    invoice = relationship("Invoice", back_populates="line_items")

class PurchaseOrder(BaseModel):
    __tablename__ = "purchase_orders"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True)
    po_number = Column(String(100), nullable=False, index=True)
    supplier_name = Column(String(255), nullable=False)
    order_date = Column(Date, nullable=True)
    currency = Column(String(10), default="INR")
    subtotal = Column(Numeric(18, 4), nullable=False)
    tax_amount = Column(Numeric(18, 4), default=Decimal("0.00"))
    total_amount = Column(Numeric(18, 4), nullable=False)
    delivery_terms = Column(String(255), nullable=True)
    line_items_json = Column(JSON, default=list)

class Contract(BaseModel):
    __tablename__ = "contracts"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True)
    contract_number = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    parties = Column(String(500), nullable=False)
    effective_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    agreed_pricing_json = Column(JSON, default=dict) # e.g. {"Widget A": 1000.00}
    payment_terms = Column(String(255), nullable=True)
    discounts_json = Column(JSON, default=dict)
    currency = Column(String(10), default="INR")

class CreditNote(BaseModel):
    __tablename__ = "credit_notes"
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True)
    credit_note_number = Column(String(100), nullable=False, index=True)
    invoice_reference = Column(String(100), nullable=False, index=True)
    amount_credited = Column(Numeric(18, 4), nullable=False)
    currency = Column(String(10), default="INR")
    reason_for_credit = Column(Text, nullable=True)
