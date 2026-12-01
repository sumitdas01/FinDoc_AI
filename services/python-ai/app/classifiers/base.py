from abc import ABC, abstractmethod
from typing import Dict, Any, List
from app.schemas.document import ClassificationResult
from app.models.document import DocumentCategory

TAXONOMY: List[str] = [
    DocumentCategory.SUPPLIER_INVOICE.value,
    DocumentCategory.PURCHASE_ORDER.value,
    DocumentCategory.CONTRACT_AGREEMENT.value,
    DocumentCategory.CREDIT_NOTE.value,
    DocumentCategory.PAYMENT_RECEIPT.value,
    DocumentCategory.BANK_STATEMENT.value,
    DocumentCategory.TAX_DOCUMENT.value,
    DocumentCategory.DELIVERY_NOTE.value,
    DocumentCategory.OTHER.value,
    DocumentCategory.UNKNOWN.value,
]

class BaseClassifier(ABC):
    """Abstract interface isolating all classification engines."""
    
    @abstractmethod
    def classify(self, text: str, metadata: Dict[str, Any] = None) -> ClassificationResult:
        """
        Classifies input document text into the predefined 10-category financial taxonomy.
        Must enforce input truncation limits and validate output categories.
        """
        pass
