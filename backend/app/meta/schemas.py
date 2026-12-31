"""Schemas de los endpoints de metadatos."""

from pydantic import BaseModel, ConfigDict


class CountryOut(BaseModel):
    """Configuración del país del edificio del usuario."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "code": "AR",
                    "name": "Argentina",
                    "default_locale": "es-AR",
                    "default_timezone": "America/Argentina/Buenos_Aires",
                    "phone_prefix": "+54",
                    "id_document_types": ["DNI", "PASSPORT"],
                    "visitor_retention_days": 180,
                }
            ]
        }
    )

    code: str
    name: str
    default_locale: str
    default_timezone: str
    phone_prefix: str
    id_document_types: list[str]
    visitor_retention_days: int
