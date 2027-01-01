"""Router raíz de la API versión 1 (`/api/v1`)."""

from fastapi import APIRouter, Depends

from app.activity.router import router as activity_router
from app.auth.router import router as auth_router
from app.core.deps import require_csrf_header
from app.meta.router import router as meta_router
from app.packages.router import router as packages_router

# require_csrf_header corre en todos los endpoints de v1, pero solo actúa en
# POST/PUT/PATCH/DELETE: exige `X-Requested-With: ediflow` (protección CSRF de BE-04).
api_v1_router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_csrf_header)])


@api_v1_router.get("/health", tags=["system"])
def health_v1() -> dict[str, str]:
    """Indica si la API v1 está disponible."""
    return {"status": "ok"}


api_v1_router.include_router(auth_router)
api_v1_router.include_router(activity_router)
api_v1_router.include_router(meta_router)
api_v1_router.include_router(packages_router)
