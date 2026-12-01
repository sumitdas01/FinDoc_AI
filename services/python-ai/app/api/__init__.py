from fastapi import APIRouter
from app.api.health import router as health_router
from app.api.cases import router as cases_router
from app.api.documents import router as documents_router
from app.api.classify import router as classify_router
from app.api.extraction import router as extraction_router
from app.api.evaluation import router as evaluation_router
from app.api.reconciliation import router as reconciliation_router
from app.api.agents import router as agents_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(cases_router)
api_router.include_router(documents_router)
api_router.include_router(classify_router)
api_router.include_router(extraction_router)
api_router.include_router(evaluation_router)
api_router.include_router(reconciliation_router)
api_router.include_router(agents_router)

__all__ = ["api_router"]
