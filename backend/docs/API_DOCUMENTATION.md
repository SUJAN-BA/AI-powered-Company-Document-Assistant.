# API Documentation

All endpoints are documented in Swagger at `/docs` and ReDoc at `/redoc`.

## Authentication

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | No | Register a user |
| POST | `/api/auth/login` | No | Create a JWT access token |
| GET | `/api/auth/me` | Bearer | Return the current user |
| POST | `/api/auth/logout` | Bearer | End client-side token use |

Register request:

```json
{"name":"Asha Patel","email":"asha@company.com","password":"a-secure-passphrase"}
```

Login request:

```json
{"email":"asha@company.com","password":"a-secure-passphrase"}
```

Successful login response:

```json
{"access_token":"<jwt>","token_type":"bearer"}
```

## Documents

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/documents/upload` | Bearer | Upload multipart file |
| GET | `/api/documents/` | Bearer | List owned documents |
| GET | `/api/documents/{document_id}` | Bearer | Get owned document |
| DELETE | `/api/documents/{document_id}` | Bearer | Delete owned document |
| GET | `/api/documents/{document_id}/status` | Bearer | Read processing status |

Uploads return `202 Accepted` during implementation. The endpoint contract will reject unauthorised document access, unsupported types, oversized files, and duplicate stored names.

## Chat

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/chat/conversations` | Bearer | Create conversation |
| GET | `/api/chat/conversations` | Bearer | List owned conversations |
| GET | `/api/chat/conversations/{conversation_id}` | Bearer | Get conversation with messages |
| DELETE | `/api/chat/conversations/{conversation_id}` | Bearer | Delete owned conversation |
| POST | `/api/chat/conversations/{conversation_id}/messages` | Bearer | Send a question |

Message request:

```json
{"content":"What is the leave policy?","document_ids":["64b..."]}
```
