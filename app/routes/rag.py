from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles
from app.config.database import get_db
from app.models.user import User
from app.rag.rag_service import (
    get_document_context,
    index_document,
    remove_document_from_index,
    search_with_rag,
)
from app.schemas.rag import (
    IndexDocumentRequest,
    RAGContextResponse,
    RAGSearchRequest,
    RAGSearchResponse,
)


router = APIRouter(prefix="/rag", tags=["RAG"])


@router.post("/index-document")
def index_uploaded_document(
    payload: IndexDocumentRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Financial Analyst")),
):
    """Extract, chunk, embed, and store one uploaded PDF in ChromaDB."""

    return index_document(db, payload.document_id)


@router.delete("/remove-document/{id}")
def remove_indexed_document(
    id: int,
    _current_user: User = Depends(require_roles("Financial Analyst", "Auditor")),
):
    """Remove all vector chunks for a document from ChromaDB."""

    return remove_document_from_index(id)


@router.post("/search", response_model=RAGSearchResponse)
def rag_search(
    payload: RAGSearchRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Financial Analyst", "Auditor", "Client")),
):
    """Ask a question over indexed financial documents using RAG."""

    return search_with_rag(
        db=db,
        query=payload.query,
        top_k=payload.top_k,
        document_id=payload.document_id,
    )


@router.get("/context/{document_id}", response_model=RAGContextResponse)
def rag_context(
    document_id: int,
    _current_user: User = Depends(require_roles("Financial Analyst", "Auditor", "Client")),
):
    """Return indexed chunks for a document to inspect retrieved context."""

    return RAGContextResponse(
        document_id=document_id,
        chunks=get_document_context(document_id),
    )
