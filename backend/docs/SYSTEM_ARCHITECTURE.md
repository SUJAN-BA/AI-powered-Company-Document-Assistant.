# System Architecture

## Application flow

FastAPI routers validate requests and authenticated ownership, then delegate work to service modules. MongoDB stores users, document metadata/status, conversations, messages, and revoked JWT IDs. Source files are stored under the configured local upload directory. Qdrant stores embeddings and document chunk payloads.

## Authentication

Passwords are hashed with pwdlib's recommended Argon2 configuration. JWTs include subject, issue/expiry timestamps, and a unique `jti`. Protected endpoints validate signature, configured algorithm, expiry, revocation state, and active MongoDB account. Logout stores the `jti` in a TTL-backed revocation collection.

## Document processing

Uploads are size/type checked and stored with random generated filenames. Unstructured extracts elements and page metadata; LangChain's recursive splitter creates overlapping chunks. Sentence Transformers creates normalized vectors and the model's actual dimension is checked against configuration and Qdrant. MongoDB status is set to `completed` only after extraction and vector storage succeed. Failures are recorded as `failed`.

Qdrant payload contains owner, document, citation, chunk, and text fields. Query filters always require the authenticated `user_id`; any requested document IDs are independently checked in MongoDB for ownership.

## Chat and RAG

Conversations and messages are MongoDB records owned by the authenticated user. On a question, the backend validates conversation/document ownership, embeds the query, retrieves relevant Qdrant chunks, and sends only those excerpts plus the question to the configured Gemini model. Empty retrieval returns a fixed no-answer response without calling Gemini. Assistant answers and source references are persisted.

## External service and OCR limits

MongoDB, Qdrant, and Gemini are external runtime dependencies. PDF/image OCR additionally depends on Unstructured's optional parsers and system OCR tooling; unsupported or unavailable processing fails the document rather than marking it complete.

## API contract

Success and error responses use the common `{success, message, data}` envelope. Swagger is generated from FastAPI request/response models, `Path`, `Query`, `File`, and the HTTP Bearer dependency.
