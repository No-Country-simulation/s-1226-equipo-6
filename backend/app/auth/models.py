"""Modelo de intentos de login fallidos (`login_attempts`, SEC-01)."""

from datetime import datetime

from sqlalchemy import DateTime, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models import Base, UUIDPkMixin


class LoginAttempt(UUIDPkMixin, Base):
    """Un intento de login fallido. Se usa para bloquear por email + IP.

    No tiene `building_id`: el intento puede ser con un email que no existe.
    Las filas viejas se borran solas al registrar un intento nuevo.
    """

    __tablename__ = "login_attempts"
    __table_args__ = (
        Index(
            "ix_login_attempts_email_ip_address_attempted_at", "email", "ip_address", "attempted_at"
        ),
        Index("ix_login_attempts_attempted_at", "attempted_at"),
    )

    # Email normalizado (minúsculas, sin espacios), exista o no.
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    # 45 caracteres alcanzan para una IPv6 completa.
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.clock_timestamp(),
    )
