from fastapi import HTTPException
from pypdf import PdfReader


def extract_pdf_text(file_path: str) -> str:
    """Extract text from all pages of a PDF file."""

    try:
        reader = PdfReader(file_path)
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read PDF file") from exc

    text = "\n".join(pages).strip()
    if not text:
        raise HTTPException(status_code=400, detail="PDF does not contain extractable text")
    return text
