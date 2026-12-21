# API Documentation

Swagger UI is at `/docs`; the generated OpenAPI document is at `/openapi.json`.

## Response envelope

Success responses use:

```json
{"success":true,"message":"Operation completed successfully.","data":{}}
```

Errors use:

```json
{"success":false,"message":"A clear explanation of the error.","data":null}
```

Request validation errors include field locations in `message` and never echo submitted values such as passwords.

## Authentication

| Method | Path | Auth | Success status |
|---|---|---|---|
| POST | `/api/auth/register` | No | 201 |
| POST | `/api/auth/login` | No | 200 |
| GET | `/api/auth/me` | Bearer | 200 |
| POST | `/api/auth/logout` | Bearer | 200 |

`RegisterRequest`: `name` (1-100 non-whitespace characters), `email` (valid email), `password` (12-128 characters). Duplicate email returns 409. Registration response never includes `password_hash`.

`LoginRequest`: `email`, `password`. Successful response data contains `access_token` and `token_type`. Invalid credentials return 401; inactive users return 403.

Use the Swagger **Authorize** button and enter the token value returned by login. Protected operations verify JWT signature, algorithm, expiry, token revocation, and active MongoDB account status. Logout revokes the current token until its expiry.

## Documents

| Method | Path | Auth | Request parameters | Success status |
|---|---|---|---|---|
| POST | `/api/documents/upload` | Bearer | Required multipart file field `file` | 201 |
| GET | `/api/documents/` | Bearer | Query: `offset` (0+, default 0), `limit` (1-100, default 20) | 200 |
| GET | `/api/documents/{document_id}` | Bearer | Path ObjectId (24 hex characters) | 200 |
| DELETE | `/api/documents/{document_id}` | Bearer | Path ObjectId | 200 |
| GET | `/api/documents/{document_id}/status` | Bearer | Path ObjectId | 200 |

Supported extensions: PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, MD, HTML, PNG, JPG/JPEG, BMP, GIF, TIF/TIFF, WEBP, and EML. The configured maximum upload size is enforced. Unsupported extensions/MIME types return 415, empty files 400, oversized files 413, and extraction failures leave a `failed` metadata record.

Upload processing is synchronous: image files are decoded and transcribed with the configured Gemini model; extracted text and other document text then use the existing chunking, Sentence Transformers embedding, and Qdrant upsert pipeline before a successful response. Images with no readable text return 422, and OCR service failures return 503 while marking processing as failed. MongoDB stores metadata and status; local storage contains the source file. Duplicate original filenames are allowed because stored names are generated uniquely.

Document listing, reads, status, and deletion are scoped to the authenticated user. Deletion removes that user's Qdrant points, local file, and MongoDB record.

## Chat

| Method | Path | Auth | Request parameters | Success status |
|---|---|---|---|---|
| POST | `/api/chat/conversations` | Bearer | JSON `ConversationCreateRequest`; title defaults to `New conversation` | 201 |
| GET | `/api/chat/conversations` | Bearer | Query: `offset` (0+, default 0), `limit` (1-100, default 20) | 200 |
| GET | `/api/chat/conversations/{conversation_id}` | Bearer | Path ObjectId | 200 |
| DELETE | `/api/chat/conversations/{conversation_id}` | Bearer | Path ObjectId | 200 |
| POST | `/api/chat/conversations/{conversation_id}/messages` | Bearer | Path ObjectId and JSON `MessageCreateRequest` | 200 |

Message content is required, trimmed, and limited to 10,000 characters. Optional `document_ids` is an array of 1-100 ObjectId strings and must reference documents owned by the caller. Conversation and message operations are ownership-scoped.

Messages are persisted in order. Retrieval uses a mandatory `user_id` Qdrant filter and optional owned-document filter. If no chunks meet the configured score threshold, Gemini is not called and the response says that the answer could not be found in uploaded documents. Answers include source references when chunks are used.

## Common errors

| Status | Meaning |
|---|---|
| 400 | Invalid operation, such as an empty file |
| 401 | Missing, invalid, expired, or revoked token / invalid credentials |
| 403 | Inactive account |
| 404 | Resource not found or not owned by the caller |
| 409 | Duplicate email |
| 413 | File exceeds configured maximum |
| 415 | Unsupported file type or MIME type |
| 422 | Request or parameter validation failed |
| 500 | Unexpected internal error; details are logged server-side only |
| 502/503 | External AI/vector/storage service failure |
