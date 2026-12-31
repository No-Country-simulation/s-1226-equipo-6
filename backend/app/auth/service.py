"""Lógica de autenticación: validar credenciales y armar el perfil `/me`."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.schemas import MeBuilding, MeOut, MeUnit
from app.buildings.models import Building, Unit, UnitResident
from app.core.security import verify_password
from app.users.models import User


def authenticate(db: Session, email: str, password: str) -> User | None:
    """Devuelve el usuario si el email y la contraseña son correctos y está activo.

    Cualquier falla devuelve None, sin distinguir el motivo (no revelar si el email existe).
    """
    normalized_email = email.strip().lower()
    row = db.execute(
        select(User, Building.status)
        .join(Building, Building.id == User.building_id)
        .where(User.email == normalized_email)
    ).one_or_none()
    user = row[0] if row else None
    building_status = row[1] if row else None
    password_ok = verify_password(password, user.password_hash if user else None)
    if user is None or not password_ok or user.status != "active" or building_status != "active":
        return None
    user.last_login_at = datetime.now(UTC)
    db.commit()
    return user


def build_me(db: Session, user: User) -> MeOut:
    """Arma la respuesta de `/auth/me` con edificio, unidades activas y locale."""
    building = db.get(Building, user.building_id)
    if building is None:  # no debería pasar: building_id es FK obligatoria
        raise LookupError(f"El usuario {user.id} no tiene edificio.")

    units: list[Unit] = []
    if user.role == "resident":
        units = list(
            db.scalars(
                select(Unit)
                .join(UnitResident, UnitResident.unit_id == Unit.id)
                .where(
                    UnitResident.user_id == user.id,
                    UnitResident.building_id == user.building_id,
                    UnitResident.status == "active",
                    Unit.status == "active",
                )
                .order_by(Unit.code)
            ).all()
        )

    return MeOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,  # type: ignore[arg-type]  # el CHECK de la base garantiza el Literal
        locale=building.locale,
        building=MeBuilding.model_validate(building),
        units=[MeUnit.model_validate(unit) for unit in units],
    )
