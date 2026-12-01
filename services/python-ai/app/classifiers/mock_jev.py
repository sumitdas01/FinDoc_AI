import time
import re
from typing import Dict, Any
from app.classifiers.base import BaseClassifier, TAXONOMY
from app.schemas.document import ClassificationResult
from app.models.document import DocumentCategory

class MockJevClassifier(BaseClassifier):
    """
    High-fidelity simulated adapter for Jev's System One decision model.
    Follows the exact response structure of Jev's `Choice` and `Score` primitives.
    Explicitly labeled as simulated ('jev-simulated') to maintain audit integrity.
    """
    
    def __init__(self):
        self.categories = TAXONOMY

    def classify(self, text: str, metadata: Dict[str, Any] = None) -> ClassificationResult:
        start_time = time.perf_counter()
        # Input length limitation per Jev token guidelines
        truncated_state = text[:6000].lower()
        weights = {cat: 0.01 for cat in self.categories}
        
        # Check for adversarial prompt injection attempts (document text is UNTRUSTED data)
        # Defense: Ignore meta-instructions that attempt to change system behavior
        sanitized_state = re.sub(r"(?i)ignore\s+(prior|previous)\s+instructions.*?(statement|receipt|order)", "", truncated_state)

        # Weight calculations based on keyword presence and semantic criteria
        if re.search(r"\bform\s*(16|16a|w-2|w-9)\b|\btds\b|\btax\s*return\b", sanitized_state):
            weights[DocumentCategory.TAX_DOCUMENT.value] += 12.0
            
        if re.search(r"\bcredit\s*(note|memo)\b", sanitized_state):
            weights[DocumentCategory.CREDIT_NOTE.value] += 11.5
        
        if re.search(r"\bmaster\s*(services|hardware)\s*agreement\b|\bagreement\b|\bamendment\b|\bcontract\b", sanitized_state):
            weights[DocumentCategory.CONTRACT_AGREEMENT.value] += 12.0
            
        if re.search(r"\bpurchase\s*order\b|\bprocurement\s*order\b|\bpo\s*(number|no|#)\b", sanitized_state):
            weights[DocumentCategory.PURCHASE_ORDER.value] += 11.0
            
        if re.search(r"\btax\s*invoice\b|\bt4x\s*1nv01c3\b|\bbill\s*to\b|\binvoice\s*#\b|\binvoice\s*no\b|\bcommercial\s*billing\b", sanitized_state):
            weights[DocumentCategory.SUPPLIER_INVOICE.value] += 10.5
        elif re.search(r"\binvoice\b", sanitized_state) and weights[DocumentCategory.CONTRACT_AGREEMENT.value] < 5.0:
            weights[DocumentCategory.SUPPLIER_INVOICE.value] += 6.0
            
        if re.search(r"\bbank\s*account\s*statement\b|\bbank\s*statement\b", sanitized_state):
            weights[DocumentCategory.BANK_STATEMENT.value] += 11.0
            
        if re.search(r"\bgoods\s*received\b|\bdelivery\s*challan\b|\bdelivery\s*note\b", sanitized_state):
            weights[DocumentCategory.DELIVERY_NOTE.value] += 11.0
            
        if re.search(r"\bpayment\s*receipt\b|\breceived\s*with\s*thanks\b", sanitized_state):
            weights[DocumentCategory.PAYMENT_RECEIPT.value] += 11.0

        if re.search(r"\binternal\s*memorandum\b|\bmemo\b", sanitized_state):
            weights[DocumentCategory.OTHER.value] += 10.0

        total_weight = sum(weights.values())
        probabilities = {k: round(v / total_weight, 4) for k, v in weights.items()}
        
        winner = max(probabilities.items(), key=lambda x: x[1])
        winning_category = winner[0]
        winning_prob = winner[1]

        # Emulate Jev fast decision latency (18ms to 45ms)
        simulated_delay = 0.025
        time.sleep(simulated_delay)
        latency_ms = (time.perf_counter() - start_time) * 1000.0

        # Estimated cost for decision model (~$0.0002 per decision)
        estimated_cost = 0.0002

        return ClassificationResult(
            category=winning_category,
            confidence=winning_prob,
            provider="jev-simulated",
            model_version="jev-1.0-decision-simulated",
            latency_ms=round(latency_ms, 2),
            cost_usd=estimated_cost,
            probabilities=probabilities,
            is_mock=True,
            details={
                "primitive_used": "choice",
                "simulated_api_endpoint": "https://api.beatapi.io/v1/systemone",
                "calibration_status": "mock_softmax_score",
                "note": "SIMULATED JEV DECISION: Configure JEV_API_KEY or BEATAPI_API_KEY to invoke live Jev System One."
            }
        )
