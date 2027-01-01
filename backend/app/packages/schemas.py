"""Schemas de entrada y salida de la API de paquetes."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

PackageStatus = Literal["received", "notified", "delivered", "returned"]

_OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None


class PackageCreate(BaseModel):
    """Body de `POST /api/v1/packages`. El estado y building_id los pone el servidor."""

    model_config = ConfigDict(extra="forbid")

    unit_id: uuid.UUID
    recipient_user_id: uuid.UUID | None = Field(
        default=None, description="Residente de la unidad al que va dirigido, si se sabe."
    )
    carrier: _OptionalText = Field(default=None, examples=["Correo Argentino"])
    tracking_code: _OptionalText = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] | None = (
        Field(default=None, examples=["Caja mediana"])
    )


class PackageDeliver(BaseModel):
    """Body de `POST /api/v1/packages/{id}/deliver`."""

    model_config = ConfigDict(extra="forbid")

    picked_up_by: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ] = Field(description="Quién retiró el paquete.", examples=["Lucía Gómez (titular)"])


class PackageRead(BaseModel):
    """Un paquete tal como lo devuelve la API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    building_id: uuid.UUID
    unit_id: uuid.UUID
    unit_code: str
    recipient_user_id: uuid.UUID | None
    carrier: str | None
    tracking_code: str | None
    description: str | None
    status: PackageStatus
    received_by_user_id: uuid.UUID
    received_at: datetime
    notified_at: datetime | None
    delivered_by_user_id: uuid.UUID | None
    picked_up_by: str | None
    delivered_at: datetime | None
    returned_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PackagePage(BaseModel):
    """Respuesta paginada (docs/05-api.md)."""

    items: list[PackageRead]
    total: int
    limit: int
    offset: int
