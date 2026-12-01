import os
import re
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from app.rag.chunker import DocumentChunk
from app.config import settings

class BaseVectorStore(ABC):
    @abstractmethod
    def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        pass

    @abstractmethod
    def search(
        self,
        query: str,
        tenant_id: str,
        case_id: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def delete_case_index(self, case_id: str) -> None:
        pass

def compute_deterministic_embedding(text: str, dim: int = 384) -> List[float]:
    """
    Computes a deterministic normalized dense embedding vector for zero-cost, offline environments.
    Maps token semantic n-grams to vector coordinates using hashing with unit L2 norm.
    """
    vec = np.zeros(dim, dtype=np.float32)
    tokens = re.findall(r"\w+", text.lower())
    if not tokens:
        return vec.tolist()

    for token in tokens:
        # Simple polynomial rolling hash
        h = 0
        for char in token:
            h = (h * 31 + ord(char)) % dim
        vec[h] += 1.0

    # L2 normalize
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.tolist()

class ChromaVectorStore(BaseVectorStore):
    """
    Production ChromaDB implementation of BaseVectorStore.
    Enforces tenant and case boundary filtering on all semantic lookups.
    """

    def __init__(self, persist_dir: Optional[str] = None):
        self.persist_dir = persist_dir or settings.CHROMA_PERSIST_DIR
        os.makedirs(self.persist_dir, exist_ok=True)
        
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="findoc_financial_evidence",
            metadata={"description": "Financial document chunks and contractual rate cards"}
        )

    def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        if not chunks:
            return

        ids = [c.chunk_id for c in chunks]
        documents = [c.content for c in chunks]
        metadatas = [{
            "document_id": c.document_id,
            "case_id": c.case_id,
            "tenant_id": c.tenant_id,
            "page_number": c.page_number,
            "clause_reference": c.clause_reference or "STANDARD_BODY",
        } for c in chunks]

        embeddings = [compute_deterministic_embedding(c.content) for c in chunks]

        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings
        )

    def search(
        self,
        query: str,
        tenant_id: str,
        case_id: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        query_embedding = compute_deterministic_embedding(query)

        # Enforce tenant and case boundaries
        where_filter = {
            "$and": [
                {"tenant_id": tenant_id},
                {"case_id": case_id}
            ]
        }

        # If extra filters provided (e.g. document_id), merge
        if filter_metadata:
            for k, v in filter_metadata.items():
                where_filter["$and"].append({k: v})

        results = self.collection.query(
            query_embeddings=[query_embedding],
            where=where_filter,
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )

        output: List[Dict[str, Any]] = []
        if results and results.get("ids") and len(results["ids"]) > 0:
            for i, chunk_id in enumerate(results["ids"][0]):
                doc_text = results["documents"][0][i]
                meta = results["metadatas"][0][i]
                dist = results["distances"][0][i] if "distances" in results else 0.0
                relevance = round(max(0.0, 1.0 - (dist / 2.0)), 3)

                output.append({
                    "chunk_id": chunk_id,
                    "document_id": meta["document_id"],
                    "case_id": meta["case_id"],
                    "page_number": meta["page_number"],
                    "clause_reference": meta.get("clause_reference"),
                    "content": doc_text,
                    "relevance_score": relevance
                })

        return output

    def delete_case_index(self, case_id: str) -> None:
        self.collection.delete(where={"case_id": case_id})
