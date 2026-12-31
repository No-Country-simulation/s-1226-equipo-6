"""Catálogo de países: todo lo que cambia entre países vive acá (BE-18, D-02, D-10).

Está en código y no en la base porque cambia poco y así queda versionado en Git.
Para sumar un país se agrega una entrada en COUNTRIES; ningún módulo hace
`if country == ...`. Guía completa: docs/guias/agregar-un-pais.md.
"""

from typing import TypedDict


class CountryConfig(TypedDict):
    """Configuración de un país."""

    name: str
    default_locale: str  # BCP 47, ej. es-AR
    default_timezone: str  # IANA, ej. America/Lima
    phone_prefix: str  # código de país E.164, ej. +54
    id_document_types: list[str]  # tipos de documento válidos (D-10)
    visitor_retention_days: int  # días que se guardan los datos de visitantes (D-08)


COUNTRIES: dict[str, CountryConfig] = {
    "AR": {
        "name": "Argentina",
        "default_locale": "es-AR",
        "default_timezone": "America/Argentina/Buenos_Aires",
        "phone_prefix": "+54",
        "id_document_types": ["DNI", "PASSPORT"],
        "visitor_retention_days": 180,
    },
    "PE": {
        "name": "Perú",
        "default_locale": "es-PE",
        "default_timezone": "America/Lima",
        "phone_prefix": "+51",
        "id_document_types": ["DNI", "CE", "PASSPORT"],
        "visitor_retention_days": 180,
    },
}


class UnsupportedCountryError(ValueError):
    """El país no está en el catálogo."""

    def __init__(self, country_code: str) -> None:
        supported = ", ".join(sorted(COUNTRIES))
        super().__init__(f"País no soportado: {country_code!r}. Soportados: {supported}.")
        self.country_code = country_code


def is_supported_country(country_code: str) -> bool:
    """Indica si el país está en el catálogo."""
    return country_code in COUNTRIES


def country_defaults(country_code: str) -> CountryConfig:
    """Devuelve una copia de la configuración del país. Si no existe, UnsupportedCountryError."""
    try:
        config = COUNTRIES[country_code]
    except KeyError:
        raise UnsupportedCountryError(country_code) from None
    return {**config, "id_document_types": list(config["id_document_types"])}


def all_id_document_types() -> frozenset[str]:
    """Todos los tipos de documento de todos los países (validación sin país conocido)."""
    return frozenset(t for config in COUNTRIES.values() for t in config["id_document_types"])
