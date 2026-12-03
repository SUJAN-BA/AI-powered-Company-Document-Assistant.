# AI-Powered Company Document Assistant Backend

Modular FastAPI backend for authentication, document processing, and RAG chat.

## Setup

```powershell
cd "D:\AI Assistant\backend"
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The application reads configuration from the existing `backend\.env` file regardless of the current working directory. Required service credentials and configuration have no localhost or development fallbacks; startup fails if a required setting is missing. Keep `.env` as the only source of runtime configuration.

For scanned PDFs/images, install Tesseract OCR and the system dependencies required by Unstructured. OCR support depends on those tools being available on the host.

## Run

```powershell
uvicorn app.main:app --reload
```

Swagger is available at `http://127.0.0.1:8000/docs`; ReDoc is at `/redoc`.

## Initialize databases

MongoDB schema and indexes:

```python
import asyncio
from app.core.database import create_database_schema
asyncio.run(create_database_schema())
```

Qdrant collection:

```python
import asyncio
from app.core.vector_database import create_vector_collection
asyncio.run(create_vector_collection())
```

Document upload and chat require MongoDB, Qdrant, Gemini configuration, and the dependencies in `requirements.txt`. API tests use in-memory database fakes and mock external services; they do not write to the configured database.

## Test

```powershell
python -m pytest -q
```
