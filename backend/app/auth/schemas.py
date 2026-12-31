"""Schemas del contrato de autenticación (lo consumen FE-02 y FE-03)."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["admin", "reception", "resident"]


class LoginIn(BaseModel):
    """Credenciales del login."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"email": "admin@ediflow.dev", "password": "EdiFlow2026!"}]}
    )

    # str y no EmailStr: evita sumar la dependencia email-validator. El formato
    # no importa acá: si el email no existe, la respuesta es el mismo 401 genérico.
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class MeBuilding(BaseModel):
    """Edificio del usuario autenticado."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    country_code: str
    locale: str
    timezone: str


class MeUnit(BaseModel):
    """Unidad activa vinculada al residente."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    floor: str | None


class MeOut(BaseModel):
    """Usuario autenticado con su rol, edificio, unidades y locale."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "9b2e4c1a-3f5d-4e6a-8b7c-1d2e3f4a5b6c",
                    "email": "residente@ediflow.dev",
                    "full_name": "Lucía Gómez",
                    "role": "resident",
                    "locale": "es-AR",
                    "building": {
                        "id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
                        "name": "Torre EdiFlow",
                        "country_code": "AR",
                        "locale": "es-AR",
                        "timezone": "America/Argentina/Buenos_Aires",
                    },
                    "units": [
                        {"id": "6ba7b811-9dad-11d1-80b4-00c04fd430c8", "code": "4B", "floor": "4"}
                    ],
                }
            ]
        }
    )

    id: uuid.UUID
    email: str
    full_name: str
    role: Role
    locale: str = Field(description="Locale BCP 47 del edificio (D-02), ej. es-AR.")
    building: MeBuilding
    units: list[MeUnit] = Field(description="Unidades activas. Vacío para admin y recepción.")
