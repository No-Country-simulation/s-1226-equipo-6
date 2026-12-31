"""Schemas de respuesta del registro de actividad."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

EntityType = Literal["package", "visit", "visitor", "service_request", "reservation"]


class ActivityLogRead(BaseModel):
    """Un evento del registro de actividad."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    building_id: uuid.UUID
    unit_id: uuid.UUID | None
    actor_type: Literal["user", "system"]
    actor_user_id: uuid.UUID | None
    entity_type: EntityType
    entity_id: uuid.UUID
    action: str
    from_status: str | None
    to_status: str | None
    metadata: dict[str, Any] = Field(validation_alias=AliasChoices("metadata_", "metadata"))
    created_at: datetime


class ActivityLogPage(BaseModel):
    """Respuesta paginada (docs/05-api.md)."""

    items: list[ActivityLogRead]
    total: int
    limit: int
    offset: int
