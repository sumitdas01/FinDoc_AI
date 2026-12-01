import re
from typing import List, Dict, Any

class DocumentChunk:
    def __init__(
        self,
        chunk_id: str,
        document_id: str,
        case_id: str,
        tenant_id: str,
        page_number: int,
        content: str,
        clause_reference: str = None,
        metadata: Dict[str, Any] = None
    ):
        self.chunk_id = chunk_id
        self.document_id = document_id
        self.case_id = case_id
        self.tenant_id = tenant_id
        self.page_number = page_number
        self.content = content
        self.clause_reference = clause_reference
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "case_id": self.case_id,
            "tenant_id": self.tenant_id,
            "page_number": self.page_number,
            "content": self.content,
            "clause_reference": self.clause_reference,
            **self.metadata
        }

class StructureAwareChunker:
    """
    Structure-aware chunker tailored for financial & legal contracts.
    Preserves clause boundaries (e.g. 'SECTION 2.1', 'Clause 4', 'Table Line #')
    and records page numbers for precise audit grounding.
    """

    @staticmethod
    def chunk_document_page(
        text: str,
        page_number: int,
        document_id: str,
        case_id: str,
        tenant_id: str,
        max_chunk_chars: int = 500,
        overlap_chars: int = 50
    ) -> List[DocumentChunk]:
        chunks: List[DocumentChunk] = []

        # Detect structural boundaries like SECTION X, Clause Y, or blank lines
        paragraphs = re.split(r"\n{2,}|(?=SECTION\s+\d+|Clause\s+\d+)", text)
        cleaned_paras = [p.strip() for p in paragraphs if p.strip()]

        current_clause = None
        chunk_idx = 1

        for para in cleaned_paras:
            # Check for clause / section header
            clause_match = re.search(r"(SECTION\s+[\d\.]+|Clause\s+[\d\.]+|Article\s+[\d\.]+)", para, re.IGNORECASE)
            if clause_match:
                current_clause = clause_match.group(1).upper()

            # If paragraph fits within budget, keep whole
            if len(para) <= max_chunk_chars:
                chunk_id = f"{document_id}_p{page_number}_c{chunk_idx}"
                chunks.append(DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    case_id=case_id,
                    tenant_id=tenant_id,
                    page_number=page_number,
                    content=para,
                    clause_reference=current_clause
                ))
                chunk_idx += 1
            else:
                # Sub-split long paragraph with character overlap
                start = 0
                while start < len(para):
                    end = min(start + max_chunk_chars, len(para))
                    sub_text = para[start:end]
                    chunk_id = f"{document_id}_p{page_number}_c{chunk_idx}"
                    chunks.append(DocumentChunk(
                        chunk_id=chunk_id,
                        document_id=document_id,
                        case_id=case_id,
                        tenant_id=tenant_id,
                        page_number=page_number,
                        content=sub_text,
                        clause_reference=current_clause
                    ))
                    chunk_idx += 1
                    start += (max_chunk_chars - overlap_chars)

        return chunks
