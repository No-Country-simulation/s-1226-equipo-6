"""Modelo de paquetes (`packages`). Flujo: docs/04-flujos/paquete.md."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.buildings.models import Unit
from app.packages.states import STATUSES
from app.shared.models import Base, BuildingScopedMixin, TimestampMixin, UUIDPkMixin


def _sql_in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


class Package(UUIDPkMixin, TimestampMixin, BuildingScopedMixin, Base):
    """Paquete o correspondencia que recibe recepción para una unidad.

    Nunca se borra: se cierra pasando a `delivered` o `returned`.
    """

    __tablename__ = "packages"
    __table_args__ = (
        CheckConstraint(f"status IN ({_sql_in(STATUSES)})", name="status_valid"),
        # DOC-04: al entregar hay que saber quién retiró, cuándo y quién entregó.
        CheckConstraint(
            "status <> 'delivered' OR (picked_up_by IS NOT NULL AND delivered_at IS NOT NULL"
            " AND delivered_by_user_id IS NOT NULL)",
            name="delivered_has_pickup",
        ),
        CheckConstraint(
            "status <> 'returned' OR returned_at IS NOT NULL", name="returned_has_date"
        ),
        Index("ix_packages_building_id_status", "building_id", "status"),
        Index("ix_packages_unit_id_created_at", "unit_id", text("created_at DESC")),
        Index("ix_packages_status_notified_at", "status", "notified_at"),
    )

    unit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("units.id", ondelete="RESTRICT"), nullable=False
    )
    recipient_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    carrier: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tracking_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="received")

    received_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    picked_up_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Se carga junto con el paquete para devolver el código de unidad en la API.
    unit: Mapped[Unit] = relationship(lazy="joined")

    @property
    def unit_code(self) -> str:
        return self.unit.code

    def __str__(self) -> str:
        return f"Paquete {self.tracking_code or self.id} · Unidad {self.unit.code}"
