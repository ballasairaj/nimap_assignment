from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, require_roles
from app.config.database import get_db
from app.models.document import Document
from app.models.user import User
from app.schemas.document import DocumentResponse, DocumentSearchResponse
from app.schemas.document import DocumentCreateRequest
from app.services.document_service import create_document, delete_document, search_documents
from app.rag.rag_service import index_document, remove_document_from_index


router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Financial Analyst")),
):
    """Upload a PDF, store metadata, and index it for RAG search."""

    payload = DocumentCreateRequest(
        title=title,
        company_name=company_name,
        document_type=document_type,
    )
    document = create_document(db, payload, file, current_user)
    index_document(db, document.id)
    return document


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return all uploaded document metadata records."""

    return db.query(Document).order_by(Document.created_at.desc()).all()


@router.get("/search", response_model=list[DocumentSearchResponse])
def search_document_metadata(
    q: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Search document metadata by title, company, type, or document id."""

    return search_documents(db, q)


@router.get("/{id}", response_model=DocumentResponse)
def get_document(
    id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return metadata for one document."""

    document = db.get(Document, id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.delete("/{id}")
def remove_document(
    id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Financial Analyst", "Auditor")),
):
    """Delete a document's metadata, file, and vector index entries."""

    remove_document_from_index(id)
    delete_document(db, id)
    return {"message": "Document deleted successfully"}
