import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

from bson import ObjectId
from fastapi import HTTPException
import pytest

from app.core.database import get_database
from app.main import app
from app.schemas.chat import SourceReference
from app.services import chat_service, rag_service
from tests.helpers import add_user


def test_conversation_message_history_and_delete(monkeypatch, api):
    client, database = api
    user, headers = add_user(database)

    async def fake_answer(_database, _user, question, _document_ids=None):
        return (
            f"Answer to: {question}",
            [SourceReference(document_id="a" * 24, filename="policy.txt", page_number=1, chunk_index=0)],
        )

    monkeypatch.setattr(chat_service, "answer_question", fake_answer)

    created = client.post("/api/chat/conversations", headers=headers, json={})
    assert created.status_code == 201
    body = created.json()
    assert body["success"] is True
    conversation_id = body["data"]["id"]
    assert body["data"]["title"] == "New conversation"

    blank_title = client.post(
        "/api/chat/conversations",
        headers=headers,
        json={"title": "   "},
    )
    assert blank_title.status_code == 422

    for question in ("What is the policy?", "Who does it cover?"):
        sent = client.post(
            f"/api/chat/conversations/{conversation_id}/messages",
            headers=headers,
            json={"content": question},
        )
        assert sent.status_code == 200
        assert sent.json()["data"]["role"] == "assistant"
        assert sent.json()["data"]["content"] == f"Answer to: {question}"
        assert sent.json()["data"]["source_references"][0]["filename"] == "policy.txt"

    blank_message = client.post(
        f"/api/chat/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "   "},
    )
    assert blank_message.status_code == 422

    long_message = client.post(
        f"/api/chat/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "x" * 10_001},
    )
    assert long_message.status_code == 422

    invalid_document_id = client.post(
        f"/api/chat/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "question", "document_ids": ["invalid"]},
    )
    assert invalid_document_id.status_code == 422
    foreign_user, _foreign_headers = add_user(database, email="foreign-doc-owner@example.com")
    foreign_document_id = ObjectId()
    database.documents.documents.append(
        {
            "_id": foreign_document_id,
            "user_id": ObjectId(foreign_user["id"]),
            "original_filename": "private.txt",
        }
    )
    inaccessible_document = client.post(
        f"/api/chat/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "question", "document_ids": [str(foreign_document_id)]},
    )
    assert inaccessible_document.status_code == 404

    listed = client.get("/api/chat/conversations?offset=0&limit=5", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["data"]["total"] == 1
    assert listed.json()["data"]["items"][0]["id"] == conversation_id

    detail = client.get(f"/api/chat/conversations/{conversation_id}", headers=headers)
    assert detail.status_code == 200
    assert [message["role"] for message in detail.json()["data"]["messages"]] == [
        "user", "assistant", "user", "assistant"
    ]

    assert client.get("/api/chat/conversations/invalid", headers=headers).status_code == 422
    assert client.get(
        f"/api/chat/conversations/{ObjectId()}",
        headers=headers,
    ).status_code == 404
    assert client.get("/api/chat/conversations/?limit=101", headers=headers).status_code == 422
    assert client.get("/api/chat/conversations").status_code == 401

    foreign_user, _foreign_headers = add_user(database, email="foreign@example.com")
    foreign_conversation_id = ObjectId()
    database.conversations.documents.append(
        {
            "_id": foreign_conversation_id,
            "user_id": ObjectId(foreign_user["id"]),
            "title": "Private",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
    )
    assert client.get(
        f"/api/chat/conversations/{foreign_conversation_id}",
        headers=headers,
    ).status_code == 404
    assert client.delete(
        f"/api/chat/conversations/{foreign_conversation_id}",
        headers=headers,
    ).status_code == 404

    deleted = client.delete(
        f"/api/chat/conversations/{conversation_id}",
        headers=headers,
    )
    assert deleted.status_code == 200
    assert not any(
        message["conversation_id"] == ObjectId(conversation_id)
        for message in database.messages.documents
    )
    assert client.get(
        f"/api/chat/conversations/{conversation_id}",
        headers=headers,
    ).status_code == 404


def test_rag_empty_retrieval_does_not_call_gemini(monkeypatch):
    class EmptyQdrant:
        async def collection_exists(self, _collection):
            return False

        async def close(self):
            return None

    monkeypatch.setattr(rag_service, "get_qdrant_client", EmptyQdrant)
    answer, references = asyncio.run(
        rag_service.answer_question(
            database=object(),
            user={"id": str(ObjectId())},
            question="What is in my documents?",
        )
    )
    assert answer == rag_service.NO_CONTEXT_ANSWER
    assert references == []


def test_rag_retrieval_is_filtered_to_user_and_returns_citations(monkeypatch):
    user_id = str(ObjectId())
    document_id = str(ObjectId())
    query = {}

    class QueryPoint:
        payload = {
            "document_id": document_id,
            "filename": "synthetic.txt",
            "page_number": 2,
            "chunk_index": 0,
            "chunk_text": "The project color is violet.",
        }

    class QueryResult:
        points = [QueryPoint()]

    class Qdrant:
        async def collection_exists(self, _collection):
            return True

        async def query_points(self, **kwargs):
            query.update(kwargs)
            return QueryResult()

        async def close(self):
            return None

    async def encode_texts(_texts):
        return [[0.1, 0.2]], 2

    async def generate(_question, chunks):
        assert "The project color is violet." in chunks[0]["chunk_text"]
        return "The color is violet."

    class Documents:
        async def count_documents(self, query_filter):
            assert query_filter["user_id"] == ObjectId(user_id)
            assert query_filter["_id"]["$in"] == [ObjectId(document_id)]
            return 1

    class Database:
        documents = Documents()

    monkeypatch.setattr(rag_service, "get_qdrant_client", Qdrant)
    monkeypatch.setattr(rag_service, "encode_texts", encode_texts)
    monkeypatch.setattr(rag_service, "_generate_answer", generate)

    answer, references = asyncio.run(
        rag_service.answer_question(
            database=Database(),
            user={"id": user_id},
            question="What color is the project?",
            document_ids=[document_id],
        )
    )
    assert answer == "The color is violet."
    assert references[0].filename == "synthetic.txt"
    assert query["query_filter"].must[0].key == "user_id"
    assert query["query_filter"].must[0].match.value == user_id
    assert query["query_filter"].must[1].key == "document_id"
    assert query["query_filter"].must[1].match.any == [document_id]


def test_gemini_request_is_context_limited(monkeypatch):
    observed = {}

    class Response:
        status_code = 200
        is_error = False

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": "The project color is violet."}]}}
                ]
            }

    class AsyncClient:
        def __init__(self, timeout):
            observed["timeout"] = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, params, json):
            observed.update(url=url, params=params, payload=json)
            return Response()

    monkeypatch.setattr(
        rag_service,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="mock-key",
            gemini_api_base_url="https://api.example.test/v1beta/models",
            gemini_model_name="mock-model",
            gemini_timeout_seconds=30,
        ),
    )
    monkeypatch.setattr(rag_service.httpx, "AsyncClient", AsyncClient)
    answer = asyncio.run(
        rag_service._generate_answer(
            "What color is the project?",
            [
                {
                    "filename": "synthetic.txt",
                    "page_number": 1,
                    "chunk_text": "The project color is violet.",
                }
            ],
        )
    )
    assert answer == "The project color is violet."
    assert observed["timeout"] == 30
    assert observed["url"] == (
        "https://api.example.test/v1beta/models/mock-model:generateContent"
    )
    assert observed["params"] == {"key": "mock-key"}
    prompt = observed["payload"]["contents"][0]["parts"][0]["text"]
    assert "using only the document excerpts" in prompt
    assert "The project color is violet." in prompt


def test_gemini_auth_failure_is_not_exposed(monkeypatch):
    class Response:
        status_code = 403
        is_error = True

    class AsyncClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, *_args, **_kwargs):
            return Response()

    monkeypatch.setattr(
        rag_service,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="mock-key",
            gemini_api_base_url="https://api.example.test/v1beta/models",
            gemini_model_name="mock-model",
            gemini_timeout_seconds=30,
        ),
    )
    monkeypatch.setattr(rag_service.httpx, "AsyncClient", AsyncClient)
    with pytest.raises(HTTPException) as error:
        asyncio.run(
            rag_service._generate_answer(
                "question",
                [{"filename": "file.txt", "page_number": 1, "chunk_text": "context"}],
            )
        )
    assert error.value.status_code == 503
    assert "mock-key" not in error.value.detail


def test_gemini_timeout_returns_service_unavailable(monkeypatch):
    class AsyncClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, *_args, **_kwargs):
            raise rag_service.httpx.TimeoutException("mock timeout")

    monkeypatch.setattr(
        rag_service,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="mock-key",
            gemini_api_base_url="https://api.example.test/v1beta/models",
            gemini_model_name="mock-model",
            gemini_timeout_seconds=30,
        ),
    )
    monkeypatch.setattr(rag_service.httpx, "AsyncClient", AsyncClient)
    with pytest.raises(HTTPException) as error:
        asyncio.run(
            rag_service._generate_answer(
                "question",
                [{"filename": "file.txt", "page_number": 1, "chunk_text": "context"}],
            )
        )
    assert error.value.status_code == 503
    assert "mock timeout" not in error.value.detail
