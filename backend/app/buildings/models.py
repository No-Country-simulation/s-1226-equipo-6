"""Modelos de edificios, unidades y vínculos residente-unidad."""

import uuid
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models import Base, BuildingScopedMixin, TimestampMixin, UUIDPkMixin


class Building(UUIDPkMixin, TimestampMixin, Base):
    """Edificio administrado. No lleva building_id: es la raíz del aislamiento."""

    __tablename__ = "buildings"
    __table_args__ = (
        CheckConstraint("country_code ~ '^[A-Z]{2}$'", name="country_code_format"),
        CheckConstraint("status IN ('active', 'inactive')", name="status_valid"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    address_line: Mapped[str] = mapped_column(String, nullable=False)
    city: Mapped[str] = mapped_column(String, nullable=False)
    country_code: Mapped[str] = mapped_column(String, nullable=False)
    locale: Mapped[str] = mapped_column(String, nullable=False)
    timezone: Mapped[str] = mapped_column(String, nullable=False)
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")


class Unit(UUIDPkMixin, TimestampMixin, BuildingScopedMixin, Base):
    """Unidad (departamento, oficina o local) dentro de un edificio."""

    __tablename__ = "units"
    __table_args__ = (
        UniqueConstraint("building_id", "code"),
        CheckConstraint(
            "unit_type IN ('apartment', 'office', 'store', 'other')",
            name="unit_type_valid",
        ),
        CheckConstraint("status IN ('active', 'inactive')", name="status_valid"),
        Index("ix_units_building_id_status", "building_id", "status"),
    )

    code: Mapped[str] = mapped_column(String, nullable=False)
    floor: Mapped[str | None] = mapped_column(String, nullable=True)
    unit_type: Mapped[str] = mapped_column(String, nullable=False, default="apartment")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")


class UnitResident(UUIDPkMixin, TimestampMixin, BuildingScopedMixin, Base):
    """Vínculo de un usuario con una unidad (D-04). Sin lease_end_date (D-09)."""

    __tablename__ = "unit_residents"
    __table_args__ = (
        CheckConstraint(
            "relationship IN ('owner', 'tenant', 'family')",
            name="relationship_valid",
        ),
        CheckConstraint("status IN ('active', 'inactive')", name="status_valid"),
        Index(
            "uq_unit_residents_active",
            "unit_id",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        Index("ix_unit_residents_unit_id_status", "unit_id", "status"),
        Index("ix_unit_residents_user_id_status", "user_id", "status"),
    )

    unit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("units.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    relation_type: Mapped[str] = mapped_column("relationship", String, nullable=False)
    is_primary_contact: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
