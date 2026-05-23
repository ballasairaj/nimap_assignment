import os

from fastapi import HTTPException
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.prompts import ChatPromptTemplate
from langchain.schema import Document as LangChainDocument
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_mistralai import ChatMistralAI
from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.models.document import Document
from app.rag.pdf_loader import extract_pdf_text


def get_embedding_model() -> HuggingFaceEmbeddings:
    """Load the HuggingFace embedding model used by ChromaDB."""

    return HuggingFaceEmbeddings(model_name=settings.embedding_model_name)


def get_vector_store() -> Chroma:
    """Open the persistent ChromaDB vector store."""

    os.makedirs(settings.chroma_dir, exist_ok=True)
    return Chroma(
        collection_name="financial_documents",
        persist_directory=settings.chroma_dir,
        embedding_function=get_embedding_model(),
    )


def get_llm() -> ChatMistralAI:
    """Create the Mistral API chat model used to generate RAG answers."""

    if settings.mistral_api_key == "your-mistral-api-key":
        raise HTTPException(
            status_code=500,
            detail="MISTRAL_API_KEY is not configured in the .env file",
        )
    return ChatMistralAI(
        model=settings.mistral_model_name,
        mistral_api_key=settings.mistral_api_key,
    )


def build_chunks(document: Document) -> list[LangChainDocument]:
    """Extract PDF text and split it into searchable chunks."""

    text = extract_pdf_text(document.file_path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150)
    chunks = splitter.split_text(text)

    return [
        LangChainDocument(
            page_content=chunk,
            metadata={
                "db_document_id": document.id,
                "document_id": document.document_id,
                "title": document.title,
                "company_name": document.company_name,
                "document_type": document.document_type,
                "chunk_index": index,
            },
        )
        for index, chunk in enumerate(chunks)
    ]


def index_document(db: Session, document_id: int) -> dict:
    """Index one uploaded document in ChromaDB for semantic search."""

    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    chunks = build_chunks(document)
    vector_store = get_vector_store()
    ids = [f"doc-{document.id}-chunk-{chunk.metadata['chunk_index']}" for chunk in chunks]
    vector_store._collection.delete(where={"db_document_id": document.id})
    vector_store.add_documents(chunks, ids=ids)
    return {"message": "Document indexed successfully", "chunks_indexed": len(chunks)}


def remove_document_from_index(document_id: int) -> dict:
    """Remove all ChromaDB chunks that belong to one database document id."""

    vector_store = get_vector_store()
    vector_store._collection.delete(where={"db_document_id": document_id})
    return {"message": "Document removed from vector index"}


def rerank_with_bm25(query: str, docs: list[LangChainDocument], top_k: int) -> list[LangChainDocument]:
    """Rerank semantic matches with BM25 keyword scoring."""

    if not docs:
        return []
    tokenized_docs = [doc.page_content.lower().split() for doc in docs]
    bm25 = BM25Okapi(tokenized_docs)
    scores = bm25.get_scores(query.lower().split())
    ranked_pairs = sorted(zip(docs, scores), key=lambda item: item[1], reverse=True)
    return [doc for doc, _score in ranked_pairs[:top_k]]


def has_indexed_context(document_id: int) -> bool:
    """Check whether a document already has chunks stored in ChromaDB."""

    vector_store = get_vector_store()
    raw = vector_store.get(where={"db_document_id": document_id}, limit=1)
    return bool(raw.get("documents"))


def ensure_document_is_indexed(db: Session, document_id: int | None) -> None:
    """Index a document automatically when search is called before indexing."""

    if document_id is None:
        return
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if not has_indexed_context(document_id):
        index_document(db, document_id)


def retrieve_context(query: str, top_k: int, document_id: int | None = None) -> list[LangChainDocument]:
    """Retrieve semantically relevant chunks and rerank them."""

    vector_store = get_vector_store()
    filter_clause = {"db_document_id": document_id} if document_id else None
    docs = vector_store.similarity_search(query, k=max(top_k * 3, top_k), filter=filter_clause)
    return rerank_with_bm25(query=query, docs=docs, top_k=top_k)


def search_with_rag(
    db: Session,
    query: str,
    top_k: int,
    document_id: int | None = None,
) -> dict:
    """Run retrieval-augmented generation over financial document chunks."""

    ensure_document_is_indexed(db, document_id)
    docs = retrieve_context(query=query, top_k=top_k, document_id=document_id)
    if not docs:
        return {"answer": "No relevant context was found.", "sources": []}

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You answer questions using only the provided financial document context. "
                "If the answer is missing, say that the documents do not contain it.",
            ),
            ("human", "Question: {input}\n\nContext:\n{context}"),
        ]
    )
    chain = create_stuff_documents_chain(get_llm(), prompt)
    answer = chain.invoke({"input": query, "context": docs})

    return {
        "answer": answer,
        "sources": [
            {"content": doc.page_content[:500], "metadata": doc.metadata}
            for doc in docs
        ],
    }


def get_document_context(document_id: int) -> list[dict]:
    """Return stored Chroma chunks for one document."""

    vector_store = get_vector_store()
    raw = vector_store.get(where={"db_document_id": document_id})
    return [
        {"content": content, "metadata": metadata}
        for content, metadata in zip(raw.get("documents", []), raw.get("metadatas", []))
    ]
