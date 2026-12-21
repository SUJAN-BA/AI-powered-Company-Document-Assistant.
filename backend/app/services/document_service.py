import asyncio
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from io import BytesIO

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError
from qdrant_client.models import (
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
)

from app.core.config import get_settings
from app.core.vector_database import create_vector_collection, get_qdrant_client
from app.schemas.document import DocumentPage, DocumentResponse, DocumentStatusResponse
from app.services.embedding_service import encode_texts
from app.services.image_ocr_service import extract_image_text as extract_image_text_with_gemini
from app.utils.file_validation import validate_document_upload


logger = logging.getLogger(__name__)


class DocumentProcessingError(Exception):
    pass


IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


def _upload_directory() -> Path:
    directory = Path(get_settings().upload_directory)
    if not directory.is_absolute():
        directory = Path(__file__).resolve().parents[2] / directory
    directory.mkdir(parents=True, exist_ok=True)
    return directory.resolve()


def _document_response(document: dict) -> DocumentResponse:
    return DocumentResponse(
        id=str(document["_id"]),
        original_filename=document["original_filename"],
        file_type=document["file_type"],
        file_size=document["file_size"],
        processing_status=document["processing_status"],
        total_chunks=document.get("total_chunks", 0),
        error_message=document.get("error_message"),
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )


def _extract_chunks(file_path: str) -> list[dict]:
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except ImportError as exc:
        raise RuntimeError(
            "Document processing dependencies are not installed."
        ) from exc

    settings = get_settings()
    if Path(file_path).suffix.lower() in IMAGE_EXTENSIONS:
        try:
            with Image.open(file_path) as image:
                image = ImageOps.exif_transpose(image).convert("RGB")
                image_data = BytesIO()
                image.save(image_data, format="PNG")
        except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
            raise DocumentProcessingError("The uploaded image could not be read.") from exc

        text = asyncio.run(extract_image_text_with_gemini(image_data.getvalue()))
        if not text:
            raise DocumentProcessingError("No readable text was found in the image.")
        elements = [{"text": text, "metadata": None}]
    else:
        try:
            from unstructured.partition.auto import partition
        except ImportError as exc:
            raise RuntimeError(
                "Document processing dependencies are not installed."
            ) from exc
        elements = partition(filename=file_path)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        add_start_index=True,
    )
    chunks = []
    for element in elements:
        if isinstance(element, dict):
            text = str(element.get("text") or "").strip()
            metadata = element.get("metadata")
        else:
            text = str(getattr(element, "text", "") or "").strip()
            metadata = getattr(element, "metadata", None)
        if not text:
            continue
        page_number = getattr(metadata, "page_number", None)
        section = getattr(metadata, "section", None)
        for content in splitter.split_text(text):
            if content.strip():
                chunks.append(
                    {
                        "text": content,
                        "page_number": page_number,
                        "section": section,
                    }
                )
    if not chunks:
        raise DocumentProcessingError("No readable text was found in the document.")
    return chunks


async def _store_chunks(
    document_id: str,
    user_id: str,
    filename: str,
    chunks: list[dict],
) -> None:
    texts = [chunk["text"] for chunk in chunks]
    vectors, dimension = await encode_texts(texts)
    await create_vector_collection(dimension)
    client = get_qdrant_client()
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={
                "chunk_id": str(uuid.uuid4()),
                "user_id": user_id,
                "document_id": document_id,
                "filename": filename,
                "page_number": chunk["page_number"],
                "chunk_index": index,
                "chunk_text": chunk["text"],
                "section": chunk.get("section"),
            },
        )
        for index, (chunk, vector) in enumerate(zip(chunks, vectors))
    ]
    try:
        await client.upsert(
            collection_name=get_settings().qdrant_collection_name,
            points=points,
            wait=True,
        )
    finally:
        await client.close()


async def _delete_document_vectors(user_id: str, document_id: str) -> None:
    settings = get_settings()
    client = get_qdrant_client()
    try:
        if await client.collection_exists(settings.qdrant_collection_name):
            await client.delete(
                collection_name=settings.qdrant_collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="user_id",
                            match=MatchValue(value=user_id),
                        ),
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id),
                        ),
                    ]
                ),
                wait=True,
            )
    finally:
        await client.close()


async def upload_document(database, user: dict, file: UploadFile) -> DocumentResponse:
    settings = get_settings()
    original_filename = Path(file.filename or "").name
    if not original_filename:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A filename is required.",
        )

    content = await file.read(settings.max_upload_size_mb * 1024 * 1024 + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    try:
        extension = validate_document_upload(
            original_filename,
            file.content_type or "",
            len(content),
            settings.max_upload_size_mb * 1024 * 1024,
        )
    except OverflowError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = _upload_directory() / stored_filename
    try:
        await asyncio.to_thread(file_path.write_bytes, content)
    except OSError as exc:
        logger.exception("Could not store uploaded document")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage is currently unavailable.",
        ) from exc

    now = datetime.now(timezone.utc)
    document = {
        "user_id": ObjectId(user["id"]),
        "original_filename": original_filename,
        "stored_filename": stored_filename,
        "file_type": extension.lstrip("."),
        "file_size": len(content),
        "file_path": str(file_path),
        "processing_status": "processing",
        "total_chunks": 0,
        "error_message": None,
        "created_at": now,
        "updated_at": now,
    }

    try:
        result = await database.documents.insert_one(document)
    except Exception as exc:
        await asyncio.to_thread(file_path.unlink, missing_ok=True)
        logger.exception("Could not save uploaded document metadata")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document metadata storage is currently unavailable.",
        ) from exc

    document_id = str(result.inserted_id)
    try:
        chunks = await asyncio.to_thread(_extract_chunks, str(file_path))
        await _store_chunks(
            document_id=document_id,
            user_id=user["id"],
            filename=original_filename,
            chunks=chunks,
        )
        now = datetime.now(timezone.utc)
        await database.documents.update_one(
            {"_id": result.inserted_id, "user_id": ObjectId(user["id"])},
            {
                "$set": {
                    "processing_status": "completed",
                    "total_chunks": len(chunks),
                    "updated_at": now,
                    "error_message": None,
                }
            },
        )
        document.update(
            processing_status="completed",
            total_chunks=len(chunks),
            updated_at=now,
        )
    except Exception as exc:
        logger.exception("Document processing failed for document %s", document_id)
        try:
            await _delete_document_vectors(user["id"], document_id)
        except Exception:
            logger.exception("Could not clean up vectors for failed document %s", document_id)
        try:
            await database.documents.update_one(
                {"_id": result.inserted_id, "user_id": ObjectId(user["id"])},
                {
                    "$set": {
                        "processing_status": "failed",
                        "error_message": "Document processing failed.",
                        "updated_at": datetime.now(timezone.utc),
                    }
                },
            )
        except Exception:
            logger.exception("Could not update failed processing status")
        if isinstance(exc, DocumentProcessingError):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document processing is temporarily unavailable.",
        ) from exc

    document["_id"] = result.inserted_id
    return _document_response(document)


async def list_documents(
    database,
    user: dict,
    offset: int,
    limit: int,
) -> DocumentPage:
    owner = ObjectId(user["id"])
    collection = database.documents
    total = await collection.count_documents({"user_id": owner})
    cursor = (
        collection.find({"user_id": owner})
        .sort("created_at", -1)
        .skip(offset)
        .limit(limit)
    )
    documents = await cursor.to_list(length=limit)
    return DocumentPage(
        items=[_document_response(document) for document in documents],
        total=total,
        offset=offset,
        limit=limit,
    )


def _document_id(document_id: str) -> ObjectId:
    if not ObjectId.is_valid(document_id):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Document ID must be a 24-character hexadecimal ObjectId.",
        )
    return ObjectId(document_id)


async def _owned_document(database, user: dict, document_id: str) -> dict:
    result = await database.documents.find_one(
        {"_id": _document_id(document_id), "user_id": ObjectId(user["id"])}
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    return result


async def get_document(database, user: dict, document_id: str) -> DocumentResponse:
    return _document_response(await _owned_document(database, user, document_id))


async def get_document_status(
    database,
    user: dict,
    document_id: str,
) -> DocumentStatusResponse:
    document = await _owned_document(database, user, document_id)
    return DocumentStatusResponse(
        id=str(document["_id"]),
        processing_status=document["processing_status"],
        total_chunks=document.get("total_chunks", 0),
        error_message=document.get("error_message"),
    )


async def delete_document(database, user: dict, document_id: str) -> None:
    document = await _owned_document(database, user, document_id)
    try:
        await _delete_document_vectors(user["id"], document_id)
    except Exception as exc:
        logger.exception("Could not remove document vectors")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document vectors could not be removed.",
        ) from exc

    stored_path = Path(document["file_path"]).resolve()
    upload_directory = _upload_directory()
    if not stored_path.is_relative_to(upload_directory):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored document path is invalid.",
        )
    try:
        await asyncio.to_thread(stored_path.unlink, missing_ok=True)
    except OSError as exc:
        logger.exception("Could not remove stored document")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stored document could not be removed.",
        ) from exc

    await database.documents.delete_one(
        {"_id": document["_id"], "user_id": ObjectId(user["id"])}
    )
