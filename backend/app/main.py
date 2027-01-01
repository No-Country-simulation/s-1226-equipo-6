"""Punto de entrada de la API de EdiFlow."""

from fastapi import FastAPI

from app.admin.panel import setup_admin
from app.api.v1 import api_v1_router
from app.core.config import settings
from app.core.cors import setup_cors
from app.core.errors import register_exception_handlers

app = FastAPI(
    title="EdiFlow API",
    version="0.1.0",
    description="API para la gestión de edificios residenciales.",
)

register_exception_handlers(app)
setup_cors(app, settings.cors_origins)
app.include_router(api_v1_router)
admin = setup_admin(app)  # panel /admin (BE-05)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    """Indica si la API está activa."""
    return {"status": "ok"}
