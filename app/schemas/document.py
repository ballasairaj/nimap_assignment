from datetime import datetime

from pydantic import BaseModel, Field


class DocumentCreateRequest(BaseModel):
    """Metadata accepted with a PDF upload."""

    title: str = Field(min_length=2, max_length=255)
    company_name: str = Field(min_length=2, max_length=255)
    document_type: str = Field(min_length=2, max_length=100)


class DocumentResponse(BaseModel):
    """Document metadata returned to API clients."""

    id: int
    document_id: str
    title: str
    company_name: str
    document_type: str
    uploaded_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentSearchResponse(BaseModel):
    """A document metadata search result."""

    document: DocumentResponse
    matched_fields: list[str]
