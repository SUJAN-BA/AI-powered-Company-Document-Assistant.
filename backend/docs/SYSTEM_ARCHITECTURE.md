# System Architecture

## Day 4 foundation

The FastAPI application is organized into core configuration and infrastructure, Pydantic schemas, MongoDB/Pydantic data models, route modules, service boundaries, authentication dependencies, and utilities.

Day 5 and later will implement:

1. Registration/login and JWT issuance.
2. Multipart document storage and metadata.
3. Unstructured extraction and LangChain chunking.
4. Sentence Transformers embeddings.
5. Qdrant writes and owner-filtered retrieval.
6. Gemini answer generation with source references.
7. Conversation persistence.

## Storage boundaries

- MongoDB stores users, document metadata, conversations, and messages.
- Local storage holds uploaded files today.
- Qdrant stores chunk vectors and payload metadata.
- S3 is an explicit future storage implementation behind the document service, not a Day 4 replacement.

## Security

JWT bearer authentication is required for document and chat APIs. Passwords will use pwdlib Argon2 hashing. MongoDB and Qdrant operations must constrain all reads and writes by `user_id`; document and conversation lookups must additionally verify ownership.
