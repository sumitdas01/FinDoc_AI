import re
import time
from typing import Dict, Any
from app.classifiers.base import BaseClassifier, TAXONOMY
from app.schemas.document import ClassificationResult
from app.models.document import DocumentCategory

class RulesBaselineClassifier(BaseClassifier):
    """
    Explainable deterministic classifier using regex and token heuristics.
    Serves as the non-AI baseline for performance and latency comparisons.
    """
    
    def __init__(self):
        self.rules = [
            (
                DocumentCategory.CREDIT_NOTE.value,
                [r"\bcredit\s*note\b", r"\bcredit\s*memo\b", r"\bamount\s*credited\b"]
            ),
            (
                DocumentCategory.SUPPLIER_INVOICE.value,
                [r"\btax\s*invoice\b", r"\binvoice\s*no\b", r"\bbill\s*to\b", r"\bdue\s*date\b", r"\btotal\s*payable\b", r"\binvoice\b"]
            ),
            (
                DocumentCategory.PURCHASE_ORDER.value,
                [r"\bpurchase\s*order\b", r"\bpo\s*number\b", r"\border\s*date\b", r"\bvendor\s*code\b"]
            ),
            (
                DocumentCategory.CONTRACT_AGREEMENT.value,
                [r"\bmaster\s*services\s*agreement\b", r"\bagreement\s*dated\b", r"\bby\s*and\s*between\b", r"\bcontract\b", r"\bindemnification\b"]
            ),
            (
                DocumentCategory.BANK_STATEMENT.value,
                [r"\bbank\s*statement\b", r"\baccount\s*statement\b", r"\bopening\s*balance\b", r"\bclosing\s*balance\b"]
            ),
            (
                DocumentCategory.TAX_DOCUMENT.value,
                [r"\bform\s*16\b", r"\bw-2\b", r"\bw-9\b", r"\bgst\s*return\b", r"\btax\s*return\b"]
            ),
            (
                DocumentCategory.DELIVERY_NOTE.value,
                [r"\bgoods\s*received\b", r"\bdelivery\s*challan\b", r"\bpacking\s*slip\b", r"\bconsignment\s*note\b"]
            ),
            (
                DocumentCategory.PAYMENT_RECEIPT.value,
                [r"\bpayment\s*receipt\b", r"\bofficial\s*receipt\b", r"\breceived\s*with\s*thanks\b"]
            ),
        ]

    def classify(self, text: str, metadata: Dict[str, Any] = None) -> ClassificationResult:
        start_time = time.perf_counter()
        # Input length safety limit
        sample = text[:4000].lower()
        
        scores: Dict[str, int] = {cat: 0 for cat in TAXONOMY}
        
        for category, patterns in self.rules:
            for pat in patterns:
                matches = len(re.findall(pat, sample))
                scores[category] += matches * 2

        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        winner, top_score = sorted_scores[0]
        
        if top_score == 0:
            winner = DocumentCategory.UNKNOWN.value
            confidence = 0.50
        else:
            total_points = sum(scores.values())
            confidence = min(0.95, round(top_score / max(1, total_points), 4))

        # Build normalized probability distribution
        total_p = sum(scores.values()) or 1
        probabilities = {k: round(v / total_p, 4) for k, v in scores.items() if v > 0}
        if not probabilities:
            probabilities = {DocumentCategory.UNKNOWN.value: 1.0}

        latency_ms = (time.perf_counter() - start_time) * 1000.0

        return ClassificationResult(
            category=winner,
            confidence=confidence,
            provider="rules-baseline",
            model_version="regex-heuristic-v1",
            latency_ms=round(latency_ms, 2),
            cost_usd=0.0,
            probabilities=probabilities,
            is_mock=False,
            details={"matched_patterns": top_score}
        )
