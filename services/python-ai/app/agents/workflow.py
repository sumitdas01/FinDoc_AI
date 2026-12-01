import uuid
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
from app.agents.state import InvestigationState
from app.agents.nodes import (
    review_document_completeness,
    check_ingestion_and_extraction,
    execute_reconciliation,
    retrieve_evidence_citations,
    synthesize_discrepancy_explanation,
    route_human_review,
    generate_dossier_report
)
from app.database import SessionLocal
from app.models.case import Case
from app.models.investigation import InvestigationRun, WorkflowStatus

def step_limit_guard(state: InvestigationState) -> Literal["proceed", "terminate"]:
    """
    Bounded cycle guard: guarantees the agent terminates within max_steps
    and never enters an infinite loop.
    """
    if state.get("step_count", 0) >= state.get("max_steps", 10):
        return "terminate"
    return "proceed"

def build_investigation_graph():
    """
    Builds and compiles the bounded LangGraph state graph for financial investigation.
    """
    builder = StateGraph(InvestigationState)

    # Add Nodes
    builder.add_node("review_document_completeness", review_document_completeness)
    builder.add_node("check_ingestion_and_extraction", check_ingestion_and_extraction)
    builder.add_node("execute_reconciliation", execute_reconciliation)
    builder.add_node("retrieve_evidence_citations", retrieve_evidence_citations)
    builder.add_node("synthesize_discrepancy_explanation", synthesize_discrepancy_explanation)
    builder.add_node("route_human_review", route_human_review)
    builder.add_node("generate_dossier_report", generate_dossier_report)

    # Add Directed Edges
    builder.add_edge(START, "review_document_completeness")
    builder.add_edge("review_document_completeness", "check_ingestion_and_extraction")
    builder.add_edge("check_ingestion_and_extraction", "execute_reconciliation")
    builder.add_edge("execute_reconciliation", "retrieve_evidence_citations")
    builder.add_edge("retrieve_evidence_citations", "synthesize_discrepancy_explanation")
    builder.add_edge("synthesize_discrepancy_explanation", "route_human_review")
    builder.add_edge("route_human_review", "generate_dossier_report")
    builder.add_edge("generate_dossier_report", END)

    return builder.compile()

# Pre-compile the investigation workflow
investigation_workflow = build_investigation_graph()

def run_investigation_workflow(case_id: str, max_steps: int = 10) -> Dict[str, Any]:
    """
    Orchestrates the bounded financial discrepancy investigation workflow.
    Creates an audit trail record and executes the compiled LangGraph state graph.
    """
    db = SessionLocal()
    try:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise ValueError(f"Case with ID {case_id} not found.")

        tenant_id = case.tenant_id

        # Initialize InvestigationRun record
        run_record = InvestigationRun(
            id=str(uuid.uuid4()),
            case_id=case_id,
            status=WorkflowStatus.RUNNING.value,
            current_node="START",
            state_payload={}
        )
        db.add(run_record)
        db.commit()
        run_id = run_record.id
    finally:
        db.close()

    # Initial state
    initial_state: InvestigationState = {
        "case_id": case_id,
        "tenant_id": tenant_id,
        "run_id": run_id,
        "documents": [],
        "document_types": [],
        "completeness_status": "UNKNOWN",
        "missing_document_types": [],
        "extracted_data_available": False,
        "reconciliation_findings": [],
        "total_discrepancy_amount": "0.0000",
        "evidence_citations": [],
        "policy_risk_level": "LOW",
        "requires_human_review": False,
        "human_review_reason": "",
        "synthesis_explanation": "",
        "recommended_actions": [],
        "audit_trail": [],
        "step_count": 0,
        "max_steps": max_steps,
        "current_node": "START",
        "report_markdown": "",
        "error": None
    }

    # Execute LangGraph state workflow
    final_state = investigation_workflow.invoke(initial_state)
    return final_state
