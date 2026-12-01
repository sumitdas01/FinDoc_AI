from app.rag.chunker import StructureAwareChunker
from app.rag.vector_store import ChromaVectorStore, compute_deterministic_embedding
from app.rag.retriever import FinancialRetriever

def test_structure_aware_chunker():
    contract_text = """
    SECTION 1: RECITALS
    This agreement is between Buyer and Supplier.

    SECTION 2: PRICING
    The unit price shall be strictly INR 1,000.00.
    """
    chunks = StructureAwareChunker.chunk_document_page(
        text=contract_text,
        page_number=1,
        document_id="doc_1",
        case_id="case_1",
        tenant_id="tenant_1"
    )
    assert len(chunks) >= 2
    assert chunks[0].page_number == 1
    assert chunks[0].clause_reference in ["SECTION 1", "SECTION 1: RECITALS"] or "SECTION" in chunks[0].content

def test_deterministic_embedding():
    emb1 = compute_deterministic_embedding("Pricing clause INR 1000")
    emb2 = compute_deterministic_embedding("Pricing clause INR 1000")
    emb3 = compute_deterministic_embedding("Different text entirely")

    assert len(emb1) == 384
    # Deterministic check
    assert emb1 == emb2
    assert emb1 != emb3

def test_rag_tenant_isolation_and_citations():
    vector_store = ChromaVectorStore()
    
    # Add chunks for Tenant A
    chunks_a = StructureAwareChunker.chunk_document_page(
        text="SECTION 4: PAYMENT TERMS. Net 30 days payment deadline.",
        page_number=2,
        document_id="doc_a",
        case_id="case_a",
        tenant_id="tenant_a"
    )
    vector_store.add_chunks(chunks_a)

    retriever = FinancialRetriever(vector_store)

    # 1. Query within authorized tenant & case
    res_authorized = retriever.query_case_evidence(
        tenant_id="tenant_a",
        case_id="case_a",
        query="Which clause defines the payment deadline?"
    )
    assert res_authorized["has_evidence"] is True
    assert len(res_authorized["citations"]) > 0
    assert res_authorized["citations"][0]["page_number"] == 2

    # 2. Strict Tenant Isolation Check: Query with unauthorized tenant must return NO results!
    res_unauthorized = retriever.query_case_evidence(
        tenant_id="tenant_unauthorized",
        case_id="case_a",
        query="payment deadline"
    )
    assert res_unauthorized["has_evidence"] is False
    assert len(res_unauthorized["citations"]) == 0

def test_rag_api_endpoints(client):
    # 1. Create Case
    c_resp = client.post("/api/v1/cases", json={
        "tenant_id": "test-tenant-rag",
        "title": "RAG API Test Case",
        "created_by": "tester@findoc.local"
    })
    case_id = c_resp.json()["id"]

    # 2. Upload Document
    contract_content = b"""
    MASTER SERVICES AGREEMENT
    SECTION 2.1 FIXED PRICING
    Agreed rate card for Server Hardware shall be fixed at strictly INR 1,000.00 per unit.
    """
    client.post(
        f"/api/v1/cases/{case_id}/documents?classifier_provider=mock-jev",
        files={"file": ("contract.txt", contract_content, "text/plain")}
    )

    # 3. Index Documents
    idx_resp = client.post(f"/api/v1/cases/{case_id}/index")
    assert idx_resp.status_code == 200
    idx_data = idx_resp.json()
    assert idx_data["total_chunks_indexed"] >= 1

    # 4. Semantic Query
    query_resp = client.post(
        f"/api/v1/cases/{case_id}/query",
        json={"query": "What unit price did the supplier contract specify?"}
    )
    assert query_resp.status_code == 200
    q_data = query_resp.json()
    assert q_data["has_evidence"] is True
    assert len(q_data["citations"]) >= 1
    assert q_data["citations"][0]["page_number"] == 1
