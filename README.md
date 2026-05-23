# Financial Document Management System with Semantic Search

A beginner-friendly FastAPI project for uploading financial PDF documents, storing metadata, assigning RBAC roles, indexing documents into ChromaDB, and asking questions with a simple RAG pipeline.

## Features

- FastAPI REST APIs
- SQLAlchemy database models
- JWT authentication
- RBAC roles: Admin, Financial Analyst, Auditor, Client
- PDF upload and metadata storage
- PDF text extraction with `pypdf`
- Chunking with LangChain
- HuggingFace embeddings
- ChromaDB vector storage
- Semantic search with BM25 reranking
- Mistral API LLM using `mistral-small-latest`

## Project Structure

```text
app/
  auth/          JWT security and auth dependencies
  config/        settings and database setup
  models/        SQLAlchemy models
  rag/           PDF extraction and RAG service
  routes/        FastAPI route modules
  schemas/       Pydantic request and response schemas
  services/      business logic
  utils/         exception helpers
uploads/         uploaded PDF files, ignored by git
chroma_db/       persisted ChromaDB data, ignored by git
requirements.txt
README.md
.env.example
.gitignore
```

## Setup

1. Create and activate a virtual environment.

```bash
python -m venv venv
venv\Scripts\activate
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Create a `.env` file from the example.

```bash
copy .env.example .env
```

4. Add your Mistral API key to `.env`.

```env
MISTRAL_API_KEY="your-real-mistral-api-key"
MISTRAL_MODEL_NAME="mistral-small-latest"
```

5. Start the API.

```bash
uvicorn app.main:app --reload
```

Open the interactive docs at:

```text
http://127.0.0.1:8000/docs
```

## Authentication Flow

Register the first user. The first registered user is automatically assigned the Admin role so the system can be managed immediately.

```http
POST /auth/register
```

```json
{
  "email": "admin@example.com",
  "full_name": "Admin User",
  "password": "secret123"
}
```

Log in to receive a JWT token. This endpoint uses OAuth2 form data, so use `username` for the email address.

```http
POST /auth/login
```

```text
Content-Type: application/x-www-form-urlencoded

username=admin@example.com&password=secret123
```

Use the returned token in protected routes:

```text
Authorization: Bearer <access_token>
```

## RBAC

Default roles are created automatically during startup:

- Admin
- Financial Analyst
- Auditor
- Client

Create a custom role:

```http
POST /roles/create
```

```json
{
  "name": "Risk Manager",
  "description": "Reviews risk-related reports",
  "permissions": ["view_documents", "use_rag"]
}
```

Assign a role to a user:

```http
POST /users/assign-role
```

```json
{
  "user_id": 2,
  "role_id": 3
}
```

View user roles and permissions:

```http
GET /users/{id}/roles
GET /users/{id}/permissions
```

## Document APIs

Upload a financial PDF with metadata:

```http
POST /documents/upload
```

Use `multipart/form-data`:

- `title`
- `company_name`
- `document_type`
- `file`

List documents:

```http
GET /documents
```

Get one document:

```http
GET /documents/{id}
```

Search metadata:

```http
GET /documents/search?q=annual
```

Delete a document:

```http
DELETE /documents/{id}
```

## RAG Workflow

1. Upload a PDF through `/documents/upload`.
2. Index it through `/rag/index-document`.
3. Ask questions through `/rag/search`.
4. Inspect stored chunks through `/rag/context/{document_id}`.

Index a document:

```http
POST /rag/index-document
```

```json
{
  "document_id": 1
}
```

Ask a RAG question:

```http
POST /rag/search
```

```json
{
  "query": "What was the company's revenue growth?",
  "document_id": 1,
  "top_k": 4
}
```

Remove a document from ChromaDB:

```http
DELETE /rag/remove-document/{id}
```

Inspect indexed context:

```http
GET /rag/context/{document_id}
```

## How RAG Works

The app extracts text from the PDF, splits it into overlapping chunks, creates embeddings with a HuggingFace sentence-transformer model, and stores the chunks in ChromaDB. During search, ChromaDB finds semantically similar chunks. The app reranks those chunks with BM25 keyword scoring, then sends the final context to Mistral to generate an answer.

## Notes

- This is designed for learning and assignments, not production deployment.
- SQLite is used by default for simplicity.
- Uploaded files and ChromaDB data are ignored by git.
- Mistral is configured through the Mistral API. Set `MISTRAL_API_KEY` before using `/rag/search`.
