import os
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.models.document import Document
from app.models.user import User
from app.schemas.document import DocumentCreateRequest


def save_uploaded_pdf(file: UploadFile) -> str:
    """Validate and save a PDF file to the configured upload directory."""

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    os.makedirs(settings.upload_dir, exist_ok=True)
    safe_name = f"{uuid4().hex}_{os.path.basename(file.filename)}"
    file_path = os.path.join(settings.upload_dir, safe_name)

    with open(file_path, "wb") as output_file:
        output_file.write(file.file.read())
    return file_path


def create_document(
    db: Session,
    payload: DocumentCreateRequest,
    file: UploadFile,
    current_user: User,
) -> Document:
    """Save a PDF and create its metadata record."""

    file_path = save_uploaded_pdf(file)
    document = Document(
        document_id=uuid4().hex,
        title=payload.title,
        company_name=payload.company_name,
        document_type=payload.document_type,
        file_path=file_path,
        uploaded_by=current_user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def search_documents(db: Session, query: str) -> list[dict]:
    """Search document metadata using simple case-insensitive matching."""

    documents = db.query(Document).all()
    query_lower = query.lower()
    results = []
    for document in documents:
        matched_fields = []
        for field_name in ("title", "company_name", "document_type", "document_id"):
            value = getattr(document, field_name)
            if query_lower in value.lower():
                matched_fields.append(field_name)
        if matched_fields:
            results.append({"document": document, "matched_fields": matched_fields})
    return results


def delete_document(db: Session, document_id: int) -> None:
    """Delete document metadata and remove its local PDF file when present."""

    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    db.delete(document)
    db.commit()
