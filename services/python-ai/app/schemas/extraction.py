from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class FieldProvenance(BaseModel):
    value: Any
    page_number: int = 1
    supporting_text: Optional[str] = None
    bounding_box: Optional[Dict[str, float]] = None
    confidence: float = 1.0
    is_verified: bool = True
    validation_status: str = "VALID"

class InvoiceLineItemSchema(BaseModel):
    line_number: int = 1
    description: str
    item_code: Optional[str] = None
    quantity: Decimal
    unit_price: Decimal
    discount: Decimal = Decimal("0.00")
    tax_rate: Decimal = Decimal("0.00")
    line_total: Decimal

class InvoiceExtractionSchema(BaseModel):
    supplier_name: str
    supplier_id: Optional[str] = None
    invoice_number: str
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    po_reference: Optional[str] = None
    currency: str = "INR"
    line_items: List[InvoiceLineItemSchema] = Field(default_factory=list)
    subtotal: Decimal
    tax_rate: Decimal = Decimal("0.00")
    tax_amount: Decimal = Decimal("0.00")
    total_payable: Decimal
    payment_terms: Optional[str] = None

class PurchaseOrderExtractionSchema(BaseModel):
    po_number: str
    supplier_name: str
    order_date: Optional[str] = None
    currency: str = "INR"
    subtotal: Decimal
    tax_amount: Decimal = Decimal("0.00")
    total_amount: Decimal
    delivery_terms: Optional[str] = None
    line_items: List[Dict[str, Any]] = Field(default_factory=list)

class ContractExtractionSchema(BaseModel):
    contract_number: str
    title: str
    parties: str
    effective_date: Optional[str] = None
    expiry_date: Optional[str] = None
    agreed_pricing: Dict[str, Decimal] = Field(default_factory=dict)
    payment_terms: Optional[str] = None
    discounts: Dict[str, Any] = Field(default_factory=dict)
    currency: str = "INR"

class CreditNoteExtractionSchema(BaseModel):
    credit_note_number: str
    invoice_reference: str
    amount_credited: Decimal
    currency: str = "INR"
    reason_for_credit: Optional[str] = None
