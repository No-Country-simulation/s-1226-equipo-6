"""Freno general del login en memoria: N intentos por minuto por IP, con cualquier email.

Es la segunda barrera. La principal es el bloqueo por email + IP de SEC-01
(`app/auth/attempts.py`), que se guarda en la base. Esta frena a quien prueba
muchos emails distintos desde la misma IP. El límite sale de
`LOGIN_IP_RATE_LIMIT_PER_MINUTE` (20 por defecto).

Alcanza para la demo (un solo proceso). Si se escala a varios procesos o servidores,
habría que moverlo a Redis o similar, porque cada proceso tendría su propio contador.
"""

import time
from collections import deque
from threading import Lock

from fastapi import HTTPException, Request, status

from app.core.config import settings

_PRUNE_THRESHOLD = 1024


class RateLimiter:
    """Ventana deslizante: permite `max_attempts` por `window_seconds` por clave."""

    def __init__(self, max_attempts: int, window_seconds: float) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()

    def _prune_expired(self, now: float) -> None:
        expired_keys = [
            key
            for key, attempts in self._attempts.items()
            if not attempts or now - attempts[-1] >= self.window_seconds
        ]
        for key in expired_keys:
            del self._attempts[key]

    def hit(self, key: str) -> int | None:
        """Registra un intento. Devuelve None si está permitido o los segundos a esperar."""
        now = time.monotonic()
        with self._lock:
            if len(self._attempts) >= _PRUNE_THRESHOLD:
                self._prune_expired(now)
            attempts = self._attempts.get(key)
            if attempts is not None:
                while attempts and now - attempts[0] >= self.window_seconds:
                    attempts.popleft()
                if not attempts:
                    del self._attempts[key]
                    attempts = None
            if attempts is not None and len(attempts) >= self.max_attempts:
                return max(1, int(self.window_seconds - (now - attempts[0])) + 1)
            if attempts is None:
                attempts = deque()
                self._attempts[key] = attempts
            attempts.append(now)
            return None

    def reset(self) -> None:
        """Borra todos los contadores (lo usan los tests)."""
        with self._lock:
            self._attempts.clear()


login_rate_limiter = RateLimiter(
    max_attempts=settings.LOGIN_IP_RATE_LIMIT_PER_MINUTE, window_seconds=60
)


def client_ip(request: Request) -> str:
    """IP del cliente. Detrás de un proxy, uvicorn tiene que correr con --proxy-headers."""
    return request.client.host if request.client else "unknown"


def limit_login_attempts(request: Request) -> None:
    """Dependencia del login: responde 429 si la IP superó el límite por minuto."""
    retry_after = login_rate_limiter.hit(client_ip(request))
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos de inicio de sesión. Probá de nuevo en un minuto.",
            headers={"Retry-After": str(retry_after)},
        )
