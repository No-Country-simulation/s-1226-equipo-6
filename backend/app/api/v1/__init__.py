"""Router raíz de la API versión 1 (`/api/v1`)."""

from fastapi import APIRouter

from app.activity.router import router as activity_router

api_v1_router = APIRouter(prefix="/api/v1")


@api_v1_router.get("/health", tags=["system"])
def health_v1() -> dict[str, str]:
    """Indica si la API v1 está disponible."""
    return {"status": "ok"}


api_v1_router.include_router(activity_router)
