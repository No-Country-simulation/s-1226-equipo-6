"""Modelos de edificios, unidades y vínculos residente-unidad."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    event,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.countries import country_defaults
from app.shared.models import Base, BuildingScopedMixin, TimestampMixin, UUIDPkMixin

if TYPE_CHECKING:
    from app.organizations.models import Organization
    from app.users.models import User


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

    # Relación para el panel /admin (BE-05): elegir la organización en un desplegable.
    organization: Mapped["Organization"] = relationship()

    def __str__(self) -> str:
        return self.name


@event.listens_for(Building, "before_insert")
def _apply_country_defaults(_mapper: Any, _connection: Any, target: Building) -> None:
    """Completa locale, timezone y retención con los valores del país (BE-18).

    Solo rellena lo que falta: si el edificio ya trae un valor, se respeta.
    Si el país no está en el catálogo, tira UnsupportedCountryError.
    """
    defaults = country_defaults(target.country_code)
    if not target.locale:
        target.locale = defaults["default_locale"]
    if not target.timezone:
        target.timezone = defaults["default_timezone"]
    building_settings = dict(target.settings or {})
    building_settings.setdefault("visitor_data_retention_days", defaults["visitor_retention_days"])
    target.settings = building_settings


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

    # Relación para el panel /admin (BE-05): elegir el edificio en un desplegable.
    building: Mapped[Building] = relationship()

    def __str__(self) -> str:
        return f"Unidad {self.code}"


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

    # Relaciones para el panel /admin (BE-05). building_id sale de la unidad elegida.
    unit: Mapped[Unit] = relationship()
    user: Mapped["User"] = relationship()
