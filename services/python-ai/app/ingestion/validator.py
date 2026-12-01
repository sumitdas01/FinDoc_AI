import hashlib
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.config import settings

def calculate_sha256(content: bytes) -> str:
    """Computes SHA-256 hash of byte content for strict deduplication."""
    hasher = hashlib.sha256()
    hasher.update(content)
    return hasher.hexdigest()

def validate_uploaded_file(file: UploadFile, content: bytes) -> None:
    """Validates file extension, size, and non-emptiness."""
    if len(content) == 0:
        raise HTTPException(status_code=400, detail=f"File {file.filename} is completely empty (0 bytes).")
    
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File {file.filename} exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB."
        )
    
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {settings.ALLOWED_EXTENSIONS}"
        )
