"""Login del panel /admin: solo entra un usuario con role='admin' o el superusuario del .env.

Reutiliza lo que ya tiene la API:
- `verify_password` (BE-04) para validar la contraseña contra el hash Argon2.
- El freno por IP (BE-04) y el bloqueo por email + IP (SEC-01), así el panel no
  es una puerta trasera para probar contraseñas.

La sesión del panel va en su propia cookie firmada (`ediflow_admin`, solo en /admin),
separada de la cookie `session` de la API.
"""

import hmac
import uuid
from collections.abc import Callable
from typing import Any

from sqladmin.authentication import AuthenticationBackend
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request

from app.auth.attempts import clear_failures, ensure_not_locked, normalize_email, record_failure
from app.buildings.models import Building
from app.core.config import settings
from app.core.db import SessionLocal
from app.core.errors import TooManyAttempts
from app.core.rate_limit import client_ip, login_rate_limiter
from app.core.security import ACCESS_TOKEN_EXPIRE, verify_password
from app.users.models import User

ADMIN_SESSION_COOKIE = "ediflow_admin"
_SESSION_USER_KEY = "admin_user_id"
_SESSION_SUPERUSER_KEY = "admin_superuser"


def _is_superuser(email: str, password: str) -> bool:
    """Compara contra ADMIN_SUPERUSER_* en tiempo constante. Falso si no está configurado."""
    expected_email = settings.admin_superuser_email
    if expected_email is None:
        return False
    email_ok = hmac.compare_digest(normalize_email(email).encode(), expected_email.encode())
    password_ok = hmac.compare_digest(password.encode(), settings.ADMIN_SUPERUSER_PASSWORD.encode())
    return email_ok and password_ok


def _active_admin_by_email(db: Session, email: str) -> User | None:
    return db.scalar(
        select(User)
        .join(Building, Building.id == User.building_id)
        .where(
            User.email == normalize_email(email),
            User.role == "admin",
            User.status == "active",
            Building.status == "active",
        )
    )


def _active_admin_by_id(db: Session, user_id: uuid.UUID) -> User | None:
    return db.scalar(
        select(User)
        .join(Building, Building.id == User.building_id)
        .where(
            User.id == user_id,
            User.role == "admin",
            User.status == "active",
            Building.status == "active",
        )
    )


class AdminAuth(AuthenticationBackend):
    """AuthenticationBackend de SQLAdmin para EdiFlow."""

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal) -> None:
        super().__init__(
            secret_key=settings.SECRET_KEY,
            session_cookie=ADMIN_SESSION_COOKIE,
            max_age=int(ACCESS_TOKEN_EXPIRE.total_seconds()),
            path="/admin",
            same_site="strict",
            https_only=settings.session_cookie_secure,
        )
        # Los tests lo reemplazan por una fábrica atada a la base de tests.
        self.session_factory = session_factory

    async def login(self, request: Request) -> bool:
        form = await request.form()
        email = str(form.get("username") or "")
        password = str(form.get("password") or "")
        return await run_in_threadpool(
            self._login_sync, request.session, email, password, client_ip(request)
        )

    def _login_sync(
        self, session: dict[str, Any], email: str, password: str, ip_address: str
    ) -> bool:
        if login_rate_limiter.hit(ip_address) is not None:
            return False
        with self.session_factory() as db:
            try:
                ensure_not_locked(db, email, ip_address)
            except TooManyAttempts:
                return False

            if _is_superuser(email, password):
                clear_failures(db, email, ip_address)
                session.clear()
                session[_SESSION_SUPERUSER_KEY] = settings.admin_superuser_email
                return True

            user = _active_admin_by_email(db, email)
            # Siempre se verifica un hash (real o falso) para no revelar por tiempo si existe.
            password_ok = verify_password(password, user.password_hash if user else None)
            if user is None or not password_ok:
                record_failure(db, email, ip_address)
                return False

            clear_failures(db, email, ip_address)
            session.clear()
            session[_SESSION_USER_KEY] = str(user.id)
            return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        """Se llama en cada pedido al panel: la sesión tiene que seguir siendo de un admin."""
        ok = await run_in_threadpool(self._session_is_valid, request.session)
        if not ok:
            request.session.clear()
        return ok

    def _session_is_valid(self, session: dict[str, Any]) -> bool:
        superuser = session.get(_SESSION_SUPERUSER_KEY)
        if superuser is not None:
            return bool(superuser == settings.admin_superuser_email)
        raw_user_id = session.get(_SESSION_USER_KEY)
        if not raw_user_id:
            return False
        try:
            user_id = uuid.UUID(str(raw_user_id))
        except ValueError:
            return False
        with self.session_factory() as db:
            return _active_admin_by_id(db, user_id) is not None

    async def get_user_id(self, request: Request) -> Any:
        superuser = request.session.get(_SESSION_SUPERUSER_KEY)
        if superuser is not None:
            return f"superuser:{superuser}"
        return request.session.get(_SESSION_USER_KEY)
