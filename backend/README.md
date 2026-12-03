# AI-Powered Company Document Assistant - Day 4 Backend

This repository contains the modular FastAPI foundation for the Day 4 database and API design task.
Complete document processing and RAG behavior is intentionally not implemented yet.

## Setup

```powershell
cd "D:\AI Assistant\backend"
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set the embedding dimension in `.env` to match the selected Sentence Transformers model. Do not start with a guessed value.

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
