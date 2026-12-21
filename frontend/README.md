# AI-Powered Company Document Assistant

An application for securely uploading company documents, searching their
contents, and asking questions with AI-generated answers grounded in retrieved
document excerpts.

## Contributors

- SUJAN BA
- AYYAN GOWDA EA

## Features

- User registration, login, current-user lookup, and logout.
- JWT bearer authentication with password hashing and token revocation.
- Private document upload, listing, processing status, retrieval, and deletion.
- Support for PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, MD, HTML, EML,
  PNG, JPG/JPEG, BMP, GIF, TIF/TIFF, and WEBP files.
- OCR for raster images using the configured Gemini model.
- Document text extraction, chunking, Sentence Transformers embeddings, and
  Qdrant vector storage.
- Chat conversations with persistent message history.
- User-scoped semantic retrieval, optional document selection, AI answers, and
  source citations.
- React production frontend and FastAPI API served from one Uvicorn server.

## Architecture

```text
frontend/                 React, Vite, React Router, Axios
  src/api/                Auth, document, and chat API clients
  src/components/         Upload, document library, and chat UI
  src/context/            Authentication state
  src/pages/              Login, registration, and dashboard

backend/
  app/routers/            Authentication, documents, and chat endpoints
  app/services/           Auth, document processing, OCR, embeddings, and RAG
  app/core/               .env-backed settings, MongoDB, security, and Qdrant
  app/schemas/            Request and response models
  tests/                  Isolated backend API and service tests
  docs/                   API, database, and architecture documentation
```

The frontend calls the API through same-origin `/api` routes. FastAPI serves the
built React application, static assets, and client-side routes, so a separate
frontend server is not required for normal use.

Document uploads are size- and type-validated, then processed synchronously.
For images, the backend decodes the image and sends it to the configured Gemini
model for text transcription. Extracted image text follows the same chunking,
embedding, and Qdrant storage path as other documents. Chat retrieval filters
results to the authenticated user and returns source references with answers.

## Technology

| Area | Technology |
|---|---|
| Frontend | React, Vite, React Router, Axios |
| Backend API | Python, FastAPI, Uvicorn |
| Authentication | JWT, Argon2 password hashing |
| Document metadata and chat history | MongoDB with Motor |
| Vector search | Qdrant |
| OCR and answer generation | Google Gemini API |
| Text extraction and chunking | Unstructured, LangChain text splitters |
| Embeddings | Sentence Transformers |

## Configuration

The backend reads required settings and credentials from the existing
`backend/.env` file. Configure MongoDB, Qdrant, Gemini, JWT, embeddings, CORS,
upload limits, and processing settings there. Keep credentials private; do not
commit `.env` or paste secret values into source code.

The settings include `MONGODB_URL`, `DATABASE_NAME`, `JWT_SECRET_KEY`,
`JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `QDRANT_URL`, `QDRANT_API_KEY`,
`QDRANT_COLLECTION_NAME`, `GEMINI_API_KEY`, `GEMINI_API_BASE_URL`,
`GEMINI_MODEL_NAME`, `GEMINI_TIMEOUT_SECONDS`, `UPLOAD_DIRECTORY`,
`MAX_UPLOAD_SIZE_MB`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_VECTOR_DIMENSION`,
`CHUNK_SIZE`, `CHUNK_OVERLAP`, `RAG_TOP_K`, `RAG_SCORE_THRESHOLD`, and
`CORS_ORIGINS`. The application requires its configuration; it does not rely on
localhost service fallbacks.

## Setup and run

Requirements: Python 3.12, Node.js/npm, access to the configured MongoDB and
Qdrant services, and a valid Gemini API configuration. Make sure the existing
`backend/.env` is configured before starting the backend. Do not replace it
with a template containing placeholder credentials.

From the project root, install frontend packages and create the production
build:

```powershell
cd frontend
npm ci
npm run build
```

Install backend packages and start the application:

```powershell
cd ..\backend
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The frontend build is served by FastAPI from `frontend/dist`; run the backend
from the `backend/` directory so its Python application module resolves.
Re-run `npm run build` after frontend changes.

Open the application at <http://127.0.0.1:8000>. API documentation is available
at <http://127.0.0.1:8000/docs>, and the health endpoint is
<http://127.0.0.1:8000/health>. Rebuild the frontend after making UI changes.

### Optional frontend development server

For frontend-only development with Vite hot reload, run the backend in one
terminal and run Vite in another. Vite proxies `/api` requests to the backend:

```powershell
cd frontend
npm run dev
```

This is optional; the production build and single-Uvicorn setup above are the
normal way to run the complete application.

## API overview

| Area | Endpoints |
|---|---|
| Authentication | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout` |
| Documents | `POST /api/documents/upload`, `GET /api/documents/`, `GET /api/documents/{document_id}`, `GET /api/documents/{document_id}/status`, `DELETE /api/documents/{document_id}` |
| Chat | `POST /api/chat/conversations`, `GET /api/chat/conversations`, `GET /api/chat/conversations/{conversation_id}`, `POST /api/chat/conversations/{conversation_id}/messages`, `DELETE /api/chat/conversations/{conversation_id}` |

Protected endpoints require `Authorization: Bearer <access_token>`. Responses
use a common `{success, message, data}` envelope. Full request schemas and
responses are available in Swagger at `/docs`.

## Tests and checks

Run backend tests from `backend/`:

```powershell
python -m pytest -q
```

Run frontend checks from `frontend/`:

```powershell
npm run lint
npm run build
```

Backend tests use isolated fakes for application data and external services.
For live integration testing, use temporary database and vector collection
names rather than writing test data into production collections.

## Documentation

- [API documentation](../backend/docs/API_DOCUMENTATION.md)
- [Database schema](../backend/docs/DATABASE_SCHEMA.md)
- [System architecture](../backend/docs/SYSTEM_ARCHITECTURE.md)
