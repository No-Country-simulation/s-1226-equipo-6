"""Modelo del registro de actividad (`activity_log`): quién hizo qué, cuándo y sobre qué."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Uuid, event, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Mapper, mapped_column

from app.shared.models import Base, BuildingScopedMixin, TimestampMixin, UUIDPkMixin

# Valores válidos de `entity_type` (docs/03-modelo-datos.md). Las mudanzas usan
# `reservation` y la anonimización de visitantes (D-08) usa `visitor`.
ENTITY_TYPES: tuple[str, ...] = (
    "package",
    "visit",
    "visitor",
    "service_request",
    "reservation",
)
ACTOR_TYPES: tuple[str, ...] = ("user", "system")


def _sql_in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


class ActivityLog(UUIDPkMixin, TimestampMixin, BuildingScopedMixin, Base):
    """Evento de trazabilidad. Solo se inserta: nunca se actualiza ni se borra.

    Se escribe únicamente con `app.shared.audit.log_activity()`.
    """

    __tablename__ = "activity_log"
    __table_args__ = (
        CheckConstraint(f"actor_type IN ({_sql_in(ACTOR_TYPES)})", name="actor_type_valid"),
        CheckConstraint(
            "(actor_type = 'system') = (actor_user_id IS NULL)",
            name="actor_user_matches_type",
        ),
        CheckConstraint(f"entity_type IN ({_sql_in(ENTITY_TYPES)})", name="entity_type_valid"),
        Index("ix_activity_log_unit_id_created_at", "unit_id", text("created_at DESC")),
        Index("ix_activity_log_entity", "entity_type", "entity_id"),
        Index("ix_activity_log_building_id_created_at", "building_id", text("created_at DESC")),
    )

    # clock_timestamp() en lugar de now(): now() devuelve la hora de inicio de la
    # transacción, y dos eventos del mismo request quedarían con la misma hora.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.clock_timestamp(),
    )
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    unit_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("units.id", ondelete="RESTRICT"),
        nullable=True,
    )
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # El atributo se llama `metadata_` porque `metadata` está reservado por SQLAlchemy.
    # En la base y en la API el nombre es `metadata`.
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )


class ActivityLogIsInsertOnly(Exception):
    """Se intentó modificar o borrar una fila de `activity_log`."""


@event.listens_for(ActivityLog, "before_update")
def _block_update(_mapper: Mapper[Any], _connection: Any, _target: ActivityLog) -> None:
    raise ActivityLogIsInsertOnly("activity_log es de solo inserción: no se puede actualizar.")


@event.listens_for(ActivityLog, "before_delete")
def _block_delete(_mapper: Mapper[Any], _connection: Any, _target: ActivityLog) -> None:
    raise ActivityLogIsInsertOnly("activity_log es de solo inserción: no se puede borrar.")
