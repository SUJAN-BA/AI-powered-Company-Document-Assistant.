ALLOWED_DOCUMENT_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt",
    ".txt", ".csv", ".md", ".html", ".png", ".jpg", ".jpeg", ".eml",
    ".bmp", ".gif", ".tif", ".tiff", ".webp",
}

ALLOWED_MIME_TYPES = {
    ".pdf": {"application/pdf"},
    ".docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/zip"},
    ".doc": {"application/msword", "application/octet-stream"},
    ".xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/zip"},
    ".xls": {"application/vnd.ms-excel", "application/octet-stream"},
    ".pptx": {"application/vnd.openxmlformats-officedocument.presentationml.presentation", "application/zip"},
    ".ppt": {"application/vnd.ms-powerpoint", "application/octet-stream"},
    ".txt": {"text/plain"},
    ".csv": {"text/csv", "text/plain", "application/csv"},
    ".md": {"text/markdown", "text/plain"},
    ".html": {"text/html", "application/xhtml+xml"},
    ".png": {"image/png"},
    ".jpg": {"image/jpeg"},
    ".jpeg": {"image/jpeg"},
    ".bmp": {"image/bmp", "image/x-ms-bmp"},
    ".gif": {"image/gif"},
    ".tif": {"image/tiff"},
    ".tiff": {"image/tiff"},
    ".webp": {"image/webp"},
    ".eml": {"message/rfc822", "text/plain"},
}


def validate_document_extension(filename: str) -> bool:
    from pathlib import Path
    return Path(filename).suffix.lower() in ALLOWED_DOCUMENT_EXTENSIONS


def validate_document_upload(filename: str, content_type: str, size: int, max_size: int) -> str:
    from pathlib import Path

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValueError("Unsupported document file type.")
    if size > max_size:
        raise OverflowError("Document exceeds the maximum upload size.")
    mime_type = (content_type or "").split(";", 1)[0].strip().lower()
    if mime_type not in ALLOWED_MIME_TYPES[extension] and mime_type != "application/octet-stream":
        raise ValueError("The uploaded file content type does not match its extension.")
    return extension
