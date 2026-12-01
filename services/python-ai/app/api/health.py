import os
import time
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.config import settings

router = APIRouter(tags=["Health"])

START_TIME = time.time()

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check validating database connectivity, storage, and runtime config."""
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    storage_writable = os.access(settings.STORAGE_DIR, os.W_OK)

    return {
        "status": "online" if db_status == "healthy" else "degraded",
        "service": settings.PROJECT_NAME,
        "database": db_status,
        "storage": {
            "path": str(settings.STORAGE_DIR),
            "writable": storage_writable
        },
        "ai_providers": {
            "default_classifier": settings.DEFAULT_CLASSIFIER,
            "jev_api_configured": bool(settings.JEV_API_KEY),
            "openai_api_configured": bool(settings.OPENAI_API_KEY),
            "gemini_api_configured": bool(settings.GEMINI_API_KEY)
        },
        "uptime_seconds": round(time.time() - START_TIME, 2)
    }
