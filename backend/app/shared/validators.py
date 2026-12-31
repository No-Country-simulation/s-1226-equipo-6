"""Validadores Pydantic reutilizables que dependen del país del edificio (BE-18).

Uso en un schema:

    class VisitorIn(BaseModel):
        full_name: str
        id_document_type: IdDocumentType
        id_document_number: str
        phone: PhoneE164 | None = None

FastAPI valida el body sin conocer el edificio: ahí solo se revisa el formato
(teléfono con `+` y válido, tipo de documento de algún país del catálogo).
Después, en el endpoint o el service, se vuelve a validar con el país del edificio:

    payload = validate_for_country(payload, country_code)

Si algo no corresponde al país, responde 422 con el formato estándar de docs/05-api.md.
"""

from typing import Annotated, Any

import phonenumbers
from fastapi.exceptions import RequestValidationError
from pydantic import AfterValidator, BaseModel, ValidationError, ValidationInfo
from pydantic_core import PydanticCustomError

from app.shared.countries import all_id_document_types, country_defaults


def _context_country(info: ValidationInfo) -> str | None:
    context = info.context if isinstance(info.context, dict) else {}
    country = context.get("country_code")
    return country if isinstance(country, str) else None


def normalize_phone_e164(raw_phone: str, country_code: str | None = None) -> str:
    """Valida el teléfono y lo devuelve en E.164 (ej. +541122334455).

    Con `country_code` acepta números locales de ese país (ej. "11 2233-4455" en AR).
    Sin país, el número tiene que venir con `+` y código de país.
    """
    try:
        parsed = phonenumbers.parse(raw_phone, country_code)
    except phonenumbers.NumberParseException:
        raise PydanticCustomError(
            "phone_invalid", "El teléfono no tiene un formato válido."
        ) from None
    if not phonenumbers.is_valid_number(parsed):
        raise PydanticCustomError("phone_invalid", "El teléfono no es un número válido.")
    if country_code is not None and phonenumbers.region_code_for_number(parsed) != country_code:
        raise PydanticCustomError(
            "phone_wrong_country",
            "El teléfono no corresponde al país del edificio ({country_code}).",
            {"country_code": country_code},
        )
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def normalize_id_document_type(raw_type: str, country_code: str | None = None) -> str:
    """Valida el tipo de documento contra el catálogo del país (o de todos si no hay país)."""
    value = raw_type.strip().upper()
    allowed = (
        set(country_defaults(country_code)["id_document_types"])
        if country_code is not None
        else all_id_document_types()
    )
    if value not in allowed:
        raise PydanticCustomError(
            "id_document_type_invalid",
            "Tipo de documento no válido para el país. Opciones: {options}.",
            {"options": ", ".join(sorted(allowed))},
        )
    return value


def _phone_validator(value: str, info: ValidationInfo) -> str:
    return normalize_phone_e164(value, _context_country(info))


def _id_document_type_validator(value: str, info: ValidationInfo) -> str:
    return normalize_id_document_type(value, _context_country(info))


PhoneE164 = Annotated[str, AfterValidator(_phone_validator)]
"""Teléfono normalizado a E.164. Con contexto `country_code`, valida contra ese país."""

IdDocumentType = Annotated[str, AfterValidator(_id_document_type_validator)]
"""Tipo de documento del catálogo. Con contexto `country_code`, solo los de ese país."""


def validate_for_country[ModelT: BaseModel](payload: ModelT, country_code: str) -> ModelT:
    """Vuelve a validar el payload con el país del edificio. Si falla, 422 estándar."""
    data: dict[str, Any] = payload.model_dump()
    try:
        return type(payload).model_validate(data, context={"country_code": country_code})
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from None
