import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

from bson import ObjectId
from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.core.database import get_database
from app.main import app
from app.services import document_service
from app.services.document_service import DocumentProcessingError
from app.services import embedding_service
from app.services import image_ocr_service
from tests.fakes import FakeDatabase
from tests.helpers import add_user
from app.utils.file_validation import validate_document_upload


def test_upload_file_parameter_and_validation():
    schema = TestClient(app).get("/openapi.json").json()
    operation = schema["paths"]["/api/documents/upload"]["post"]
    request_body = operation["requestBody"]
    assert "multipart/form-data" in request_body["content"]
    file_schema = request_body["content"]["multipart/form-data"]["schema"]
    assert file_schema["$ref"].endswith("/Body_upload_document_api_documents_upload_post")


def test_unstructured_extraction_and_langchain_chunking(tmp_path):
    source = tmp_path / "policy.txt"
    text = "Employee policy details. " * 120
    source.write_text(text, encoding="utf-8")
    chunks = document_service._extract_chunks(str(source))
    assert len(chunks) > 1
    assert all(chunk["text"].strip() for chunk in chunks)
    assert "Employee policy details" in " ".join(chunk["text"] for chunk in chunks)


def test_image_extensions_and_mime_validation():
    formats = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "bmp": "image/bmp",
        "gif": "image/gif",
        "tif": "image/tiff",
        "tiff": "image/tiff",
        "webp": "image/webp",
    }
    for extension, mime_type in formats.items():
        assert validate_document_upload(
            f"scan.{extension}", mime_type, 100, 1024
        ) == f".{extension}"

    with pytest.raises(ValueError, match="content type"):
        validate_document_upload("scan.png", "text/plain", 100, 1024)
    with pytest.raises(OverflowError, match="maximum upload size"):
        validate_document_upload("scan.webp", "image/webp", 1025, 1024)


def test_image_ocr_text_flows_into_existing_chunker(tmp_path, monkeypatch):
    source = tmp_path / "scanned-note.png"
    Image.new("RGB", (20, 20), color="white").save(source)
    observed = {}

    async def fake_ocr(image_data):
        observed["image_data"] = image_data
        return "Invoice total: $125.00"

    monkeypatch.setattr(document_service, "extract_image_text_with_gemini", fake_ocr)
    chunks = document_service._extract_chunks(str(source))

    assert observed["image_data"].startswith(b"\x89PNG\r\n\x1a\n")
    assert "Invoice total: $125.00" in " ".join(chunk["text"] for chunk in chunks)
    assert all(chunk["page_number"] is None for chunk in chunks)


@pytest.mark.parametrize(
    ("extension", "image_format"),
    [
        ("jpg", "JPEG"),
        ("bmp", "BMP"),
        ("gif", "GIF"),
        ("tiff", "TIFF"),
        ("webp", "WEBP"),
    ],
)
def test_common_image_formats_are_normalized_for_ocr(
    tmp_path, monkeypatch, extension, image_format
):
    source = tmp_path / f"scan.{extension}"
    Image.new("RGB", (20, 20), color="white").save(source, format=image_format)
    observed = {}

    async def fake_ocr(image_data):
        observed["png"] = image_data.startswith(b"\x89PNG\r\n\x1a\n")
        return "Recognized image text"

    monkeypatch.setattr(document_service, "extract_image_text_with_gemini", fake_ocr)
    chunks = document_service._extract_chunks(str(source))

    assert observed["png"] is True
    assert "Recognized image text" in " ".join(chunk["text"] for chunk in chunks)


def test_unreadable_image_and_empty_ocr_are_reported(tmp_path, monkeypatch):
    invalid_image = tmp_path / "broken.png"
    invalid_image.write_bytes(b"not an image")
    with pytest.raises(DocumentProcessingError, match="could not be read"):
        document_service._extract_chunks(str(invalid_image))

    valid_image = tmp_path / "blank.png"
    Image.new("RGB", (20, 20), color="white").save(valid_image)

    async def no_text(_image_data):
        return ""

    monkeypatch.setattr(document_service, "extract_image_text_with_gemini", no_text)
    with pytest.raises(DocumentProcessingError, match="No readable text"):
        document_service._extract_chunks(str(valid_image))


def test_gemini_image_ocr_sends_image_and_returns_transcription(monkeypatch):
    observed = {}

    class Response:
        is_error = False

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": "Account number: 12345"}]}}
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
        image_ocr_service,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_api_base_url="https://api.example.test/v1beta/models",
            gemini_model_name="test-model",
            gemini_timeout_seconds=15,
        ),
    )
    monkeypatch.setattr(image_ocr_service.httpx, "AsyncClient", AsyncClient)
    transcription = asyncio.run(
        image_ocr_service.extract_image_text(b"\x89PNG test image")
    )

    image_part = observed["payload"]["contents"][0]["parts"][1]["inlineData"]
    assert transcription == "Account number: 12345"
    assert observed["url"] == (
        "https://api.example.test/v1beta/models/test-model:generateContent"
    )
    assert image_part["mimeType"] == "image/png"
    assert image_part["data"]


def test_gemini_image_ocr_returns_empty_for_image_without_text(monkeypatch):
    class Response:
        is_error = False

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": image_ocr_service.NO_TEXT_FOUND}]}}
                ]
            }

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
        image_ocr_service,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_api_base_url="https://api.example.test/v1beta/models",
            gemini_model_name="test-model",
            gemini_timeout_seconds=15,
        ),
    )
    monkeypatch.setattr(image_ocr_service.httpx, "AsyncClient", AsyncClient)
    assert asyncio.run(image_ocr_service.extract_image_text(b"png")) == ""


def test_image_upload_uses_processing_pipeline_and_tracks_ocr_failure(
    tmp_path, monkeypatch, api
):
    client, database = api
    _user, headers = add_user(database)
    monkeypatch.setattr(document_service, "_upload_directory", lambda: tmp_path)
    ocr_result = {"text": "The meeting starts at 10 AM."}
    stored_chunks = []

    async def fake_ocr(_image_data):
        return ocr_result["text"]

    async def store_chunks(**kwargs):
        stored_chunks.extend(kwargs["chunks"])

    async def delete_vectors(*_args):
        return None

    monkeypatch.setattr(document_service, "extract_image_text_with_gemini", fake_ocr)
    monkeypatch.setattr(document_service, "_store_chunks", store_chunks)
    monkeypatch.setattr(document_service, "_delete_document_vectors", delete_vectors)

    def png_bytes():
        from io import BytesIO

        image = BytesIO()
        Image.new("RGB", (20, 20), color="white").save(image, format="PNG")
        return image.getvalue()

    uploaded = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("meeting.png", png_bytes(), "image/png")},
    )
    assert uploaded.status_code == 201
    assert uploaded.json()["data"]["file_type"] == "png"
    assert uploaded.json()["data"]["processing_status"] == "completed"
    assert "The meeting starts at 10 AM." in " ".join(
        chunk["text"] for chunk in stored_chunks
    )

    ocr_result["text"] = ""
    unreadable = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("blank.png", png_bytes(), "image/png")},
    )
    assert unreadable.status_code == 422
    assert unreadable.json()["message"] == "No readable text was found in the image."
    assert database.documents.documents[-1]["processing_status"] == "failed"

    async def ocr_unavailable(_image_data):
        raise RuntimeError("Image text extraction is temporarily unavailable.")

    monkeypatch.setattr(document_service, "extract_image_text_with_gemini", ocr_unavailable)
    unavailable = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("service-error.png", png_bytes(), "image/png")},
    )
    assert unavailable.status_code == 503
    assert database.documents.documents[-1]["processing_status"] == "failed"


def test_embedding_dimension_is_derived_and_checked(monkeypatch):
    class FakeVectors:
        shape = (2, 3)

        def tolist(self):
            return [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]

    class FakeModel:
        def encode(self, texts, normalize_embeddings):
            assert texts == ["first", "second"]
            assert normalize_embeddings is True
            return FakeVectors()

    monkeypatch.setattr(embedding_service, "_get_model", lambda _name: FakeModel())
    monkeypatch.setattr(
        embedding_service,
        "get_settings",
        lambda: SimpleNamespace(
            embedding_model_name="fake-model",
            embedding_vector_dimension=3,
        ),
    )
    vectors, dimension = asyncio.run(
        embedding_service.encode_texts(["first", "second"])
    )
    assert dimension == 3
    assert len(vectors[0]) == 3


def test_upload_validation_and_success(tmp_path, monkeypatch, api):
    client, database = api
    _user, headers = add_user(database)
    monkeypatch.setattr(document_service, "_upload_directory", lambda: tmp_path)
    monkeypatch.setattr(
        document_service,
        "_extract_chunks",
        lambda _path: [{"text": "Synthetic test content", "page_number": 1, "section": None}],
    )

    async def store_chunks(**_kwargs):
        return None

    monkeypatch.setattr(document_service, "_store_chunks", store_chunks)

    empty = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty.status_code == 400

    unsupported = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("payload.exe", b"data", "application/octet-stream")},
    )
    assert unsupported.status_code == 415

    wrong_mime = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"data", "application/pdf")},
    )
    assert wrong_mime.status_code == 415

    missing_file = client.post("/api/documents/upload", headers=headers)
    assert missing_file.status_code == 422
    wrong_parameter = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"document": ("notes.txt", b"data", "text/plain")},
    )
    assert wrong_parameter.status_code == 422

    uploaded = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"Synthetic test content", "text/plain")},
    )
    assert uploaded.status_code == 201
    body = uploaded.json()
    assert body["success"] is True
    assert body["data"]["processing_status"] == "completed"
    assert body["data"]["total_chunks"] == 1
    assert len(database.documents.documents) == 1
    assert list(tmp_path.iterdir())
    second_upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"Another synthetic document", "text/plain")},
    )
    assert second_upload.status_code == 201
    assert second_upload.json()["data"]["id"] != body["data"]["id"]
    assert len({document["stored_filename"] for document in database.documents.documents}) == 2


def test_upload_size_limit_and_failed_processing_status(tmp_path, monkeypatch, api):
    client, database = api
    _user, headers = add_user(database)
    monkeypatch.setattr(document_service, "_upload_directory", lambda: tmp_path)

    async def delete_vectors(*_args):
        return None

    monkeypatch.setattr(document_service, "_delete_document_vectors", delete_vectors)

    settings = SimpleNamespace(max_upload_size_mb=0)
    monkeypatch.setattr(document_service, "get_settings", lambda: settings)
    oversized = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("large.txt", b"12", "text/plain")},
    )
    assert oversized.status_code == 413
    monkeypatch.setattr(
        document_service,
        "get_settings",
        lambda: SimpleNamespace(max_upload_size_mb=20),
    )

    def fail_extraction(_path):
        raise DocumentProcessingError("No readable text was found in the document.")

    monkeypatch.setattr(document_service, "_extract_chunks", fail_extraction)
    failed = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("scanned.txt", b"not readable", "text/plain")},
    )
    assert failed.status_code == 422
    assert database.documents.documents[0]["processing_status"] == "failed"
    assert database.documents.documents[0]["error_message"] == "Document processing failed."


def test_document_listing_ownership_and_ids(api):
    client, database = api
    user, headers = add_user(database)
    other, _other_headers = add_user(database, email="other@example.com")
    now = datetime.now(timezone.utc)
    owned_id = ObjectId()
    foreign_id = ObjectId()

    def document(_id, owner_id, filename):
        return {
            "_id": _id,
            "user_id": ObjectId(owner_id),
            "original_filename": filename,
            "stored_filename": f"{_id}.txt",
            "file_type": "txt",
            "file_size": 5,
            "file_path": "unused",
            "processing_status": "completed",
            "total_chunks": 1,
            "error_message": None,
            "created_at": now,
            "updated_at": now,
        }

    database.documents.documents.extend(
        [
            document(owned_id, user["id"], "owned.txt"),
            document(foreign_id, other["id"], "private.txt"),
        ]
    )

    listed = client.get("/api/documents/?offset=0&limit=1", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["data"]["total"] == 1
    assert len(listed.json()["data"]["items"]) == 1
    assert listed.json()["data"]["items"][0]["id"] == str(owned_id)

    own_document = client.get(f"/api/documents/{owned_id}", headers=headers)
    assert own_document.status_code == 200
    assert own_document.json()["data"]["original_filename"] == "owned.txt"
    foreign_document = client.get(f"/api/documents/{foreign_id}", headers=headers)
    assert foreign_document.status_code == 404
    invalid_id = client.get("/api/documents/not-an-object-id", headers=headers)
    assert invalid_id.status_code == 422
    invalid_pagination = client.get("/api/documents/?offset=-1", headers=headers)
    assert invalid_pagination.status_code == 422
    assert client.get("/api/documents/").status_code == 401


def test_document_status_and_delete_cleanup(tmp_path, monkeypatch, api):
    client, database = api
    user, headers = add_user(database)
    stored_path = tmp_path / "report.txt"
    stored_path.write_text("Synthetic content", encoding="utf-8")
    document_id = ObjectId()
    now = datetime.now(timezone.utc)
    database.documents.documents.append(
        {
            "_id": document_id,
            "user_id": ObjectId(user["id"]),
            "original_filename": "report.txt",
            "stored_filename": "report.txt",
            "file_type": "txt",
            "file_size": 17,
            "file_path": str(stored_path),
            "processing_status": "processing",
            "total_chunks": 0,
            "error_message": None,
            "created_at": now,
            "updated_at": now,
        }
    )
    monkeypatch.setattr(document_service, "_upload_directory", lambda: tmp_path)

    class Qdrant:
        async def collection_exists(self, _name):
            return True

        async def delete(self, **kwargs):
            self.deleted = kwargs

        async def close(self):
            return None

    qdrant = Qdrant()
    monkeypatch.setattr(document_service, "get_qdrant_client", lambda: qdrant)

    response = client.get(f"/api/documents/{document_id}/status", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["processing_status"] == "processing"
    for processing_status in ("uploaded", "completed", "failed"):
        database.documents.documents[0]["processing_status"] = processing_status
        response = client.get(f"/api/documents/{document_id}/status", headers=headers)
        assert response.json()["data"]["processing_status"] == processing_status

    deleted = client.delete(f"/api/documents/{document_id}", headers=headers)
    assert deleted.status_code == 200
    assert not stored_path.exists()
    assert not database.documents.documents
    assert qdrant.deleted["wait"] is True
    assert client.delete(f"/api/documents/{document_id}", headers=headers).status_code == 404
    assert client.delete("/api/documents/bad-id", headers=headers).status_code == 422
