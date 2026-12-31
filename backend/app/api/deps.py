"""Dependencias compartidas de los endpoints."""

from fastapi import HTTPException, status

from app.users.models import User


def get_current_user() -> User:
    """Devuelve el usuario autenticado.

    Placeholder hasta BE-04 (login): responde siempre 401. BE-04 reemplaza el cuerpo
    sin cambiar la firma, así los endpoints que ya la usan no se tocan. En los tests
    se sobreescribe con `app.dependency_overrides`.
    """
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No autenticado.")
