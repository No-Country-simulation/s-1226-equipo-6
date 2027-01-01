"""Bloqueo de login por intentos fallidos (SEC-01).

Regla: con `LOGIN_MAX_FAILED_ATTEMPTS` intentos fallidos (5) del mismo email desde la
misma IP en los últimos `LOGIN_LOCKOUT_MINUTES` (15), el siguiente intento responde
429 `TOO_MANY_ATTEMPTS`, aunque la contraseña sea correcta. Un login correcto antes
del bloqueo borra el contador. Se guarda en la base para que sobreviva a reinicios
y funcione con varios procesos.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.auth.models import LoginAttempt
from app.core.config import settings
from app.core.errors import TooManyAttempts


def normalize_email(email: str) -> str:
    """Misma normalización que el login: sin espacios y en minúsculas."""
    return email.strip().lower()


def _window_start(now: datetime) -> datetime:
    return now - timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)


def ensure_not_locked(db: Session, email: str, ip_address: str) -> None:
    """Tira TooManyAttempts (429) si el email + IP ya llegó al máximo de fallos."""
    now = datetime.now(UTC)
    count, oldest = db.execute(
        select(func.count(), func.min(LoginAttempt.attempted_at)).where(
            LoginAttempt.email == normalize_email(email),
            LoginAttempt.ip_address == ip_address,
            LoginAttempt.attempted_at > _window_start(now),
        )
    ).one()
    if count >= settings.LOGIN_MAX_FAILED_ATTEMPTS and oldest is not None:
        unlock_at = oldest + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
        retry_after = max(1, int((unlock_at - now).total_seconds()) + 1)
        minutes = settings.LOGIN_LOCKOUT_MINUTES
        raise TooManyAttempts(
            f"Demasiados intentos fallidos. Probá de nuevo en {minutes} minutos.",
            headers={"Retry-After": str(retry_after)},
        )


def record_failure(db: Session, email: str, ip_address: str) -> None:
    """Guarda un intento fallido y borra los que ya quedaron fuera de la ventana."""
    now = datetime.now(UTC)
    db.execute(delete(LoginAttempt).where(LoginAttempt.attempted_at <= _window_start(now)))
    db.add(LoginAttempt(email=normalize_email(email), ip_address=ip_address))
    db.commit()


def clear_failures(db: Session, email: str, ip_address: str) -> None:
    """Borra los intentos fallidos del email + IP después de un login correcto."""
    db.execute(
        delete(LoginAttempt).where(
            LoginAttempt.email == normalize_email(email),
            LoginAttempt.ip_address == ip_address,
        )
    )
    db.commit()
