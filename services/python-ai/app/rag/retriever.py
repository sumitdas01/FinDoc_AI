from typing import List, Dict, Any, Optional
from app.rag.vector_store import ChromaVectorStore, BaseVectorStore

class FinancialRetriever:
    """
    RAG retriever specialized for accounts payable evidence grounding.
    Enforces tenant boundaries and generates verifiable document citations.
    """

    def __init__(self, vector_store: Optional[BaseVectorStore] = None):
        self.vector_store = vector_store or ChromaVectorStore()

    def query_case_evidence(
        self,
        tenant_id: str,
        case_id: str,
        query: str,
        n_results: int = 4
    ) -> Dict[str, Any]:
        """
        Retrieves top relevant passages from case documents with page-level citations.
        Returns explicit fallback message if no matching evidence is located.
        """
        matches = self.vector_store.search(
            query=query,
            tenant_id=tenant_id,
            case_id=case_id,
            n_results=n_results
        )

        if not matches:
            return {
                "query": query,
                "has_evidence": False,
                "answer": "No supporting contractual or documentary evidence was found in this case matching the query.",
                "citations": []
            }

        top_match = matches[0]
        citations = []
        for m in matches:
            citations.append({
                "document_id": m["document_id"],
                "page_number": m["page_number"],
                "clause_reference": m["clause_reference"],
                "excerpt": m["content"],
                "relevance_score": m["relevance_score"]
            })

        answer = f"Evidence identified in Page {top_match['page_number']} ({top_match['clause_reference']}): \"{top_match['content'][:250]}...\""

        return {
            "query": query,
            "has_evidence": True,
            "answer": answer,
            "citations": citations
        }

    def retrieve_pricing_evidence(self, tenant_id: str, case_id: str, item_name: str) -> List[Dict[str, Any]]:
        """Queries for contractual unit price agreements for a given item."""
        query = f"unit price for {item_name} fixed contractual pricing agreement Schedule A"
        result = self.query_case_evidence(tenant_id, case_id, query, n_results=3)
        return result["citations"]
