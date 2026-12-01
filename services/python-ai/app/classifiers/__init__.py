from typing import Optional
from app.classifiers.base import BaseClassifier, TAXONOMY
from app.classifiers.mock_jev import MockJevClassifier
from app.classifiers.jev_classifier import JevClassifier
from app.classifiers.rules_classifier import RulesBaselineClassifier
from app.classifiers.llm_classifier import LLMClassifier
from app.config import settings

def get_classifier(provider: Optional[str] = None) -> BaseClassifier:
    """Factory to retrieve requested classification adapter."""
    selected = (provider or settings.DEFAULT_CLASSIFIER).lower()
    
    if selected == "jev":
        if settings.JEV_API_KEY or settings.BEATAPI_API_KEY:
            return JevClassifier()
        # Cleanly fall back to mock if no API key is set, preserving audit trail
        return MockJevClassifier()
    elif selected == "rules":
        return RulesBaselineClassifier()
    elif selected == "llm":
        return LLMClassifier()
    else:
        return MockJevClassifier()

__all__ = [
    "BaseClassifier",
    "TAXONOMY",
    "MockJevClassifier",
    "JevClassifier",
    "RulesBaselineClassifier",
    "LLMClassifier",
    "get_classifier"
]
