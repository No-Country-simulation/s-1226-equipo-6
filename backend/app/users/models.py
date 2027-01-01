"""Modelo de usuarios (administración, recepción y residentes)."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.models import Base, BuildingScopedMixin, TimestampMixin, UUIDPkMixin

if TYPE_CHECKING:
    from app.buildings.models import Building


class User(UUIDPkMixin, TimestampMixin, BuildingScopedMixin, Base):
    """Persona con acceso al sistema. Pertenece a un edificio; no lleva unit_id (D-04)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("role IN ('admin', 'reception', 'resident')", name="role_valid"),
        CheckConstraint("status IN ('active', 'inactive')", name="status_valid"),
        CheckConstraint(
            "(id_document_type IS NULL) = (id_document_number IS NULL)",
            name="id_document_pair",
        ),
        Index("ix_users_building_id_role_status", "building_id", "role", "status"),
        Index(
            "uq_users_one_admin_per_building",
            "building_id",
            unique=True,
            postgresql_where=text("role = 'admin' AND status = 'active'"),
        ),
    )

    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(16), nullable=True)
    id_document_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    id_document_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    role: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relación para el panel /admin (BE-05): elegir el edificio en un desplegable.
    building: Mapped["Building"] = relationship()

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"
