from typing import TypedDict, List, Dict, Any, Optional

class InvestigationState(TypedDict):
    case_id: str
    tenant_id: str
    run_id: str
    documents: List[Dict[str, Any]]
    document_types: List[str]
    completeness_status: str  # "COMPLETE" | "PARTIAL" | "MISSING_DOCS"
    missing_document_types: List[str]
    extracted_data_available: bool
    reconciliation_findings: List[Dict[str, Any]]
    total_discrepancy_amount: str
    evidence_citations: List[Dict[str, Any]]
    policy_risk_level: str  # "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"
    requires_human_review: bool
    human_review_reason: str
    synthesis_explanation: str
    recommended_actions: List[str]
    audit_trail: List[Dict[str, Any]]
    step_count: int
    max_steps: int
    current_node: str
    report_markdown: str
    error: Optional[str]
