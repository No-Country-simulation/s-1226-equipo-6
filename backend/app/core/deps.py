"""Dependencias de seguridad que usan todos los endpoints.

- `get_current_user`: usuario autenticado por la cookie `session` (401 si no).
- `require_role(...)`: limita un endpoint a ciertos roles (403 si no).
- `get_current_building`: único origen de `building_id` para los services.
- `get_resident_unit_ids`: unidades activas del residente, para filtrar lo suyo.
- `get_current_country_code`: país del edificio del usuario (BE-18).
- `require_csrf_header`: exige `X-Requested-With: ediflow` en POST/PUT/PATCH/DELETE.
"""

import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request, Security
from fastapi.security import APIKeyCookie, APIKeyHeader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.buildings.models import Building, Unit, UnitResident
from app.core.db import get_db
from app.core.errors import Forbidden, Unauthorized
from app.core.security import SESSION_COOKIE_NAME, decode_token
from app.users.models import User

# Declarar la cookie como esquema de seguridad la deja documentada en OpenAPI.
# auto_error=False: si falta, respondemos nosotros con el 401 en el formato estándar.
session_cookie = APIKeyCookie(name=SESSION_COOKIE_NAME, auto_error=False)

CSRF_HEADER_NAME = "X-Requested-With"
CSRF_HEADER_VALUE = "ediflow"
_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    token: Annotated[str | None, Depends(session_cookie)],
) -> User:
    """Lee la cookie, valida el token y que usuario y edificio sigan activos. Si no, 401."""
    if not token:
        raise Unauthorized()
    user_id = decode_token(token)
    if user_id is None:
        raise Unauthorized()
    user = db.scalar(
        select(User)
        .join(Building, Building.id == User.building_id)
        .where(
            User.id == user_id,
            User.status == "active",
            Building.status == "active",
        )
    )
    if user is None:
        raise Unauthorized()
    return user


def require_role(*roles: str) -> Callable[[User], User]:
    """Crea una dependencia que solo deja pasar a los roles indicados (si no, 403).

    Uso: `current_user: Annotated[User, Depends(require_role("admin", "reception"))]`.
    Es el único lugar donde se comparan roles: un rol nuevo se suma acá.
    """
    allowed = frozenset(roles)

    def _check_role(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed:
            raise Forbidden()
        return current_user

    return _check_role


def get_current_building(
    current_user: Annotated[User, Depends(get_current_user)],
) -> uuid.UUID:
    """Devuelve el edificio del usuario. Ningún endpoint recibe building_id del cliente."""
    return current_user.building_id


def get_resident_unit_ids(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[uuid.UUID]:
    """Unidades activas del usuario en su edificio. Para admin y recepción, lista vacía."""
    if current_user.role != "resident":
        return []
    return list(
        db.scalars(
            select(UnitResident.unit_id)
            .join(Unit, Unit.id == UnitResident.unit_id)
            .where(
                UnitResident.user_id == current_user.id,
                UnitResident.building_id == current_user.building_id,
                UnitResident.status == "active",
                Unit.status == "active",
            )
        ).all()
    )


def get_current_country_code(
    db: Annotated[Session, Depends(get_db)],
    building_id: Annotated[uuid.UUID, Depends(get_current_building)],
) -> str:
    """País (ISO 3166-1 alfa-2) del edificio del usuario. Se usa con el catálogo de países."""
    country_code = db.scalar(select(Building.country_code).where(Building.id == building_id))
    if country_code is None:  # no debería pasar: building_id es FK obligatoria
        raise Unauthorized()
    return country_code


# Solo para Swagger: aparece en "Authorize" y, una vez cargado `ediflow`, se manda en
# todos los pedidos. La validación real es la de abajo (auto_error=False).
csrf_header_scheme = APIKeyHeader(
    name=CSRF_HEADER_NAME,
    scheme_name="csrf",
    description="Escribí `ediflow`. Lo piden todos los POST/PUT/PATCH/DELETE.",
    auto_error=False,
)


def require_csrf_header(
    request: Request,
    _swagger: Annotated[str | None, Security(csrf_header_scheme)] = None,
) -> None:
    """Protección CSRF simple: los métodos que modifican datos exigen el header propio.

    La cookie es `samesite=lax`; además, un formulario de otro sitio no puede agregar
    headers personalizados, así que sin `X-Requested-With: ediflow` se rechaza con 403.
    """
    if request.method in _UNSAFE_METHODS:
        if request.headers.get(CSRF_HEADER_NAME) != CSRF_HEADER_VALUE:
            raise Forbidden(
                "Falta el header de seguridad de la solicitud.",
                code="CSRF_HEADER_MISSING",
            )
