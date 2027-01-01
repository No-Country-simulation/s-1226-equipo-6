"""Endpoints de autenticación: login, logout y usuario actual."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.auth.attempts import clear_failures, ensure_not_locked, record_failure
from app.auth.schemas import LoginIn, MeOut
from app.auth.service import authenticate, build_me
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.errors import Unauthorized
from app.core.rate_limit import client_ip, limit_login_attempts
from app.core.security import ACCESS_TOKEN_EXPIRE, SESSION_COOKIE_NAME, create_access_token
from app.users.models import User

router = APIRouter(prefix="/auth", tags=["auth"])

_INVALID_CREDENTIALS = "Email o contraseña incorrectos."


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=int(ACCESS_TOKEN_EXPIRE.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
    )


@router.post(
    "/login",
    response_model=MeOut,
    dependencies=[Depends(limit_login_attempts)],
    responses={
        401: {"description": "Credenciales incorrectas o usuario inactivo (mensaje genérico)."},
        429: {
            "description": (
                "TOO_MANY_ATTEMPTS: 5 intentos fallidos del mismo email desde la misma IP "
                "en 15 minutos. TOO_MANY_REQUESTS: más de 20 intentos por minuto desde la IP."
            )
        },
    },
)
def login(
    payload: LoginIn,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> MeOut:
    """Valida email y contraseña y setea la cookie `session` (HttpOnly). Devuelve `/me`."""
    ip_address = client_ip(request)
    ensure_not_locked(db, payload.email, ip_address)
    user = authenticate(db, payload.email, payload.password)
    if user is None:
        record_failure(db, payload.email, ip_address)
        raise Unauthorized(_INVALID_CREDENTIALS, code="INVALID_CREDENTIALS")
    clear_failures(db, payload.email, ip_address)
    _set_session_cookie(response, create_access_token(user.id))
    return build_me(db, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Borra la cookie de sesión. Es idempotente: funciona aunque no haya sesión."""
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
    )


@router.get(
    "/me",
    response_model=MeOut,
    responses={401: {"description": "Sin cookie, token inválido/vencido o usuario inactivo."}},
)
def me(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> MeOut:
    """Devuelve el usuario autenticado con su rol, edificio, unidades y locale."""
    return build_me(db, current_user)
