"""Clase base declarativa y mixins comunes de modelos SQLAlchemy 2."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, MetaData, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

# Convención de nombres alineada con `docs/03-modelo-datos.md`:
# pk_<tabla>, fk_<tabla>_<columna>, uq_<tabla>_<columnas>,
# ck_<tabla>_<regla>, ix_<tabla>_<columnas>.
NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Clase base única para todos los modelos ORM y para Alembic."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UUIDPkMixin:
    """Clave primaria UUID generada por la aplicación."""

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    """Fechas de auditoría en UTC (`timestamptz`)."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class BuildingScopedMixin:
    """Columna `building_id` obligatoria para aislamiento multiedificio."""

    @declared_attr
    def building_id(cls) -> Mapped[uuid.UUID]:
        return mapped_column(
            Uuid(as_uuid=True),
            ForeignKey("buildings.id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        )
