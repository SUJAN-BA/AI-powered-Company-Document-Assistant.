# AI-Powered Company Document Assistant

A modular FastAPI backend for an AI-powered document question-answering system using Retrieval-Augmented Generation (RAG).

The application allows users to upload company documents, process their contents, and ask questions based on the uploaded information.

## Features

- User authentication using JWT
- PDF, DOCX and TXT document processing
- Document text extraction and cleaning
- Document chunking with overlapping text
- Semantic embeddings using Sentence Transformers
- Vector storage using Qdrant Cloud
- Semantic similarity search
- AI-generated answers using Google Gemini
- Source-grounded question answering
- MongoDB database integration
- Configurable environment settings
- API documentation using Swagger UI
- Automated API testing

## Technologies Used

| Component | Technology |
|---|---|
| Programming Language | Python 3.11 |
| Backend Framework | FastAPI |
| ASGI Server | Uvicorn |
| Database | MongoDB Atlas |
| Vector Database | Qdrant Cloud |
| Large Language Model | Google Gemini |
| Embedding Model | all-MiniLM-L6-v2 |
| Document Processing | Unstructured |
| Text Chunking | LangChain Text Splitters |
| Authentication | JWT and Argon2 |
| Environment Management | Conda |
| API Testing | Swagger UI and Pytest |
| Development Tools | VS Code, Git and GitHub |

## Prerequisites

- Python 3.11
- Conda
- Git
- MongoDB Atlas account
- Qdrant Cloud account
- Google Gemini API key

## Installation and Setup (macOS)

### 1. Navigate to the project directory

```bash
cd "$HOME/Desktop/AI Assistant/AI-powered-Company-Document-Assistant."
```

### 2. Create a Conda environment

```bash
conda create -n rag-env python=3.11 -y
```

### 3. Activate the environment

```bash
conda activate rag-env
```

### 4. Verify the Python version

```bash
python --version
```

### 5. Navigate to the backend directory

```bash
cd backend
```

### 6. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Python 3.11 is recommended to avoid the NumPy dependency conflict encountered with Python 3.13.

## Environment Configuration

Create a `.env` file inside the backend directory using the provided `.env.example` file.

```bash
cp -n .env.example .env
```

Configure the following environment variables:

```env
MONGODB_URL=<your-mongodb-connection-string>
DATABASE_NAME=company_document_assistant

JWT_SECRET_KEY=<your-generated-secret>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

QDRANT_URL=<your-qdrant-cluster-url>
QDRANT_API_KEY=<your-qdrant-api-key>
QDRANT_COLLECTION_NAME=company_documents

GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_API_BASE_URL=https://generativelanguage.googleapis.com/v1beta/models
GEMINI_MODEL_NAME=gemini-3.5-flash-lite
GEMINI_TIMEOUT_SECONDS=30

UPLOAD_DIRECTORY=uploads
MAX_UPLOAD_SIZE_MB=20

EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_VECTOR_DIMENSION=384

CHUNK_SIZE=1000
CHUNK_OVERLAP=150
RAG_TOP_K=5
RAG_SCORE_THRESHOLD=0.4

CORS_ORIGINS=["http://localhost:3000","http://localhost:5173","http://127.0.0.1:5173"]
```

Generate a secure JWT secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

The application reads configuration from the backend `.env` file regardless of the current working directory.

Required service credentials must be configured before starting the application.

Never commit the `.env` file or expose database credentials and API keys.

## Initialize Databases

Run the following commands from the backend directory with the Conda environment activated.

### MongoDB Schema and Indexes

```bash
python -c "import asyncio; from app.core.database import create_database_schema; asyncio.run(create_database_schema())"
```

### Qdrant Vector Collection

```bash
python -c "import asyncio; from app.core.vector_database import create_vector_collection; asyncio.run(create_vector_collection())"
```

## Run the Application

Activate the environment:

```bash
conda activate rag-env
```

From the backend directory, start the FastAPI server:

```bash
python -m uvicorn app.main:app --reload
```

The backend will be available at:

http://127.0.0.1:8000

## API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI Schema: http://127.0.0.1:8000/openapi.json

## RAG Architecture

### Document Processing Pipeline

```text
Document Upload
      |
      v
Text Extraction
      |
      v
Text Cleaning
      |
      v
Document Chunking
      |
      v
Embedding Generation
      |
      v
Qdrant Vector Database
```

### Question Answering Pipeline

```text
User Question
      |
      v
Question Embedding
      |
      v
Vector Similarity Search
      |
      v
Retrieve Relevant Document Chunks
      |
      v
Build Context and Prompt
      |
      v
Google Gemini LLM
      |
      v
Generated Answer with Source References
```

## Project Structure

```text
AI-powered-Company-Document-Assistant/
|
|-- backend/
|   |-- app/
|   |-- docs/
|   |-- tests/
|   |-- uploads/
|   |-- .env
|   |-- .env.example
|   |-- requirements.txt
|   |-- README.md
|
|-- .gitignore
```

## Supported Document Formats

- PDF (.pdf)
- Microsoft Word (.docx)
- Plain Text (.txt)

Maximum upload size: 20 MB.

For scanned PDFs and images, install Tesseract OCR and the system dependencies required by Unstructured.

OCR support depends on the tools available on the host system.

## RAG Configuration

| Parameter | Configured Value |
|---|---|
| Embedding Model | all-MiniLM-L6-v2 |
| Vector Dimension | 384 |
| Chunk Size | 1000 |
| Chunk Overlap | 150 |
| Top-K Retrieval | 5 |
| Similarity Threshold | 0.4 |
| Gemini Timeout | 30 seconds |
| Maximum Upload Size | 20 MB |
| JWT Expiry | 60 minutes |

Chunking and retrieval parameters can be adjusted through the `.env` file based on evaluation results.

## Testing

Run automated tests from the backend directory:

```bash
python -m pytest -q
```

API tests use in-memory database fakes and mock external services. They do not write to the configured database.

## Evaluation Metrics

The RAG application will be evaluated using:

- Retrieval Precision
- Answer Accuracy
- Hallucination Rate
- Response Latency

## Security

- JWT-based authentication
- Argon2 password hashing
- Environment-based credential management
- Configurable access token expiration
- Document upload size restrictions
- Configurable CORS origins
- Sensitive credentials excluded from Git

## Stop the Application

Press:

```text
Control + C
```

To deactivate the Conda environment:

```bash
conda deactivate
```

## Future Enhancements

- React frontend integration
- Conversational follow-up questions
- Chat history management
- Advanced document management
- Improved retrieval accuracy
- Enhanced source citations
- RAG performance evaluation
- Production deployment

## Project Objective

The objective of this project is to build an AI-powered company document assistant that retrieves relevant information from uploaded documents and generates accurate, context-aware answers while minimizing hallucinations.