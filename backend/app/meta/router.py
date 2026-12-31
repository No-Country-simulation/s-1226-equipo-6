"""Endpoints de metadatos: configuración que el frontend necesita para armar formularios."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import get_current_country_code
from app.core.errors import NotFound
from app.meta.schemas import CountryOut
from app.shared.countries import UnsupportedCountryError, country_defaults

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get(
    "/country",
    response_model=CountryOut,
    responses={401: {"description": "Sin sesión."}},
)
def get_country(
    country_code: Annotated[str, Depends(get_current_country_code)],
) -> CountryOut:
    """Configuración del país del edificio del usuario (ej. para el desplegable de documento)."""
    try:
        config = country_defaults(country_code)
    except UnsupportedCountryError:
        raise NotFound(
            "El país del edificio no está en el catálogo.", code="COUNTRY_NOT_SUPPORTED"
        ) from None
    return CountryOut(code=country_code, **config)
