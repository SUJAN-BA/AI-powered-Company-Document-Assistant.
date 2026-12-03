# Database Schema

## MongoDB

Database: `company_document_assistant` (configurable by `DATABASE_NAME`).

### `users`

| Field | BSON type | Rules |
|---|---|---|
| `_id` | ObjectId | Primary key |
| `name` | string | 1-100 characters |
| `email` | string | Unique, normalized in application |
| `password_hash` | string | pwdlib hash only |
| `is_active` | bool | Default true |
| `created_at` | date | UTC datetime |
| `updated_at` | date | UTC datetime |

Indexes: unique `email`; `is_active`.

### `documents`

References `users._id` through `user_id`. Tracks original and stored filenames, ownership, local storage path, processing state, chunk count, and errors.

Indexes: compound `(user_id, created_at)` and `processing_status`.

### `conversations`

References `users._id` through `user_id`. Index: compound `(user_id, updated_at)`.

### `messages`

References `conversations._id` and `users._id`. `role` is `user` or `assistant`; `source_references` contains document IDs, filenames, page numbers, and chunk indexes. Index: compound `(conversation_id, created_at)` and `user_id`.

### `revoked_tokens`

Stores JWT `jti` values until token expiry so logout immediately invalidates an access token.

| Field | BSON type | Rules |
|---|---|---|
| `_id` | string | JWT ID; unique primary key |
| `user_id` | ObjectId | User reference |
| `expires_at` | date | Expiry timestamp |

Indexes: TTL on `expires_at` (`expireAfterSeconds: 0`).

Every protected read and write must verify `user_id == authenticated user`; conversation and message ownership must be enforced through the conversation relationship.

## Qdrant collection: `company_documents`

The embedding dimension is read from `EMBEDDING_VECTOR_DIMENSION`; it must correspond to the selected Sentence Transformers model. Cosine distance is used.

Payload fields:

| Field | Type | Purpose |
|---|---|---|
| `chunk_id` | keyword | Unique chunk identifier |
| `user_id` | keyword | Owner-based retrieval filter |
| `document_id` | keyword | Document-based retrieval filter |
| `filename` | keyword | Citation display |
| `page_number` | integer or null | Page citation |
| `chunk_index` | integer | Chunk ordering |
| `chunk_text` | text | Context stored for traceability |

Payload indexes: `user_id`, `document_id`, and `filename`. Every retrieval filter must include the authenticated user's `user_id`, plus `document_id` filters when the user selected specific documents.
