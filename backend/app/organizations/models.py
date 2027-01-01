"""Modelo de organizaciones (D-03): una sola fila en el MVP."""

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models import Base, TimestampMixin, UUIDPkMixin


class Organization(UUIDPkMixin, TimestampMixin, Base):
    """Empresa administradora. Está por encima del edificio, por eso no lleva building_id."""

    __tablename__ = "organizations"
    __table_args__ = (CheckConstraint("status IN ('active', 'inactive')", name="status_valid"),)

    name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")

    def __str__(self) -> str:
        return self.name
