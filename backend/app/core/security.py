"""Hash de contraseñas (Argon2 con pwdlib) y tokens de sesión (JWT HS256 con PyJWT)."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE = timedelta(hours=8)
SESSION_COOKIE_NAME = "session"

_password_hasher = PasswordHash.recommended()

# Hash de una contraseña que nadie conoce. Se usa cuando el email no existe para que
# el login tarde lo mismo y no revele, por tiempo de respuesta, si el email está cargado.
_DUMMY_HASH = _password_hasher.hash(uuid.uuid4().hex)


def hash_password(raw_password: str) -> str:
    """Devuelve el hash Argon2 de la contraseña. Nunca se guarda en texto plano."""
    return _password_hasher.hash(raw_password)


def verify_password(raw_password: str, password_hash: str | None) -> bool:
    """Compara la contraseña con su hash. Si no hay hash, compara contra uno falso."""
    if password_hash is None:
        _password_hasher.verify(raw_password, _DUMMY_HASH)
        return False
    try:
        return _password_hasher.verify(raw_password, password_hash)
    except Exception:  # hash con formato inválido: se trata como contraseña incorrecta
        return False


def create_access_token(user_id: uuid.UUID) -> str:
    """Crea el JWT de sesión con el id del usuario en `sub`. Vence en 8 horas."""
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": now, "exp": now + ACCESS_TOKEN_EXPIRE}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> uuid.UUID | None:
    """Valida firma y vencimiento del token. Devuelve el user_id o None si no es válido."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return uuid.UUID(str(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        return None
