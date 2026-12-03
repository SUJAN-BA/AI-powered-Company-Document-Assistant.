ALLOWED_DOCUMENT_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt",
    ".txt", ".csv", ".md", ".html", ".png", ".jpg", ".jpeg", ".eml",
}


def validate_document_extension(filename: str) -> bool:
    from pathlib import Path
    return Path(filename).suffix.lower() in ALLOWED_DOCUMENT_EXTENSIONS
