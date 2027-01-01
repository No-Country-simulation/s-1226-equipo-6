"""Reglas de negocio de paquetes. El router solo llama a estas funciones.

Cada cambio de estado sigue siempre los mismos pasos:
1. `assert_transition(actual, nuevo)` (409 si no se puede).
2. Cambiar el modelo.
3. `log_activity(...)` en la misma transacción.
4. `notify(...)` a quien corresponda.
5. `db.commit()` una sola vez al final: si algo falla, no queda nada a medias.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from fastapi import BackgroundTasks
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.buildings.models import Unit, UnitResident
from app.core.errors import Conflict, DomainError, Forbidden, NotFound
from app.notifications.service import notify
from app.packages import states
from app.packages.models import Package
from app.packages.schemas import PackageCreate
from app.shared.audit import log_activity
from app.users.models import User

ENTITY_TYPE = "package"


class RecipientNotInUnit(DomainError):
    """El destinatario indicado no es residente activo de la unidad (422)."""

    status_code = 422
    default_code = "RECIPIENT_NOT_IN_UNIT"
    default_detail = "El destinatario no es un residente activo de esa unidad."


def _now() -> datetime:
    return datetime.now(UTC)


def _get_unit(db: Session, building_id: uuid.UUID, unit_id: uuid.UUID) -> Unit:
    """Unidad del edificio. Si es de otro edificio o no existe, 404."""
    unit = db.scalar(select(Unit).where(Unit.id == unit_id, Unit.building_id == building_id))
    if unit is None:
        raise NotFound()
    return unit


def _unit_resident_ids(db: Session, unit: Unit) -> list[uuid.UUID]:
    """Residentes activos de la unidad: son los que reciben el aviso."""
    return list(
        db.scalars(
            select(UnitResident.user_id)
            .join(User, User.id == UnitResident.user_id)
            .where(
                UnitResident.unit_id == unit.id,
                UnitResident.building_id == unit.building_id,
                UnitResident.status == "active",
                User.status == "active",
            )
            .order_by(UnitResident.is_primary_contact.desc(), UnitResident.created_at)
        ).all()
    )


def _get_package(
    db: Session, building_id: uuid.UUID, package_id: uuid.UUID, *, for_update: bool = False
) -> Package:
    """Paquete del edificio. Si es de otro edificio o no existe, 404.

    `for_update=True` bloquea la fila hasta el commit: dos entregas al mismo tiempo
    no pueden pasar las dos.
    """
    query = select(Package).where(Package.id == package_id, Package.building_id == building_id)
    if for_update:
        query = query.with_for_update(of=Package)
    package = db.scalar(query)
    if package is None:
        raise NotFound()
    return package


def _mark_notified(
    db: Session,
    background_tasks: BackgroundTasks,
    package: Package,
    resident_ids: Sequence[uuid.UUID],
) -> None:
    """received -> notified. Transición automática: el actor es el sistema."""
    states.assert_transition(package.status, states.NOTIFIED)
    notify(
        db,
        background_tasks,
        user_ids=resident_ids,
        type="package.notified",
        payload={"package_id": str(package.id), "unit_code": package.unit.code},
    )
    previous = package.status
    package.status = states.NOTIFIED
    package.notified_at = _now()
    log_activity(
        db,
        actor=None,
        building_id=package.building_id,
        entity_type=ENTITY_TYPE,
        entity_id=package.id,
        action="package.notified",
        unit_id=package.unit_id,
        from_status=previous,
        to_status=states.NOTIFIED,
        metadata={"recipients": len(resident_ids)},
    )


def register_package(
    db: Session,
    background_tasks: BackgroundTasks,
    *,
    actor: User,
    building_id: uuid.UUID,
    data: PackageCreate,
) -> Package:
    """Registra un paquete (queda `received`) y avisa a los residentes (pasa a `notified`).

    Si la unidad no tiene residentes activos, el paquete queda en `received`:
    recepción lo puede entregar igual (received -> delivered).
    """
    unit = _get_unit(db, building_id, data.unit_id)
    if unit.status != "active":
        raise Conflict("La unidad está inactiva.", code="UNIT_INACTIVE")
    resident_ids = _unit_resident_ids(db, unit)
    if data.recipient_user_id is not None and data.recipient_user_id not in resident_ids:
        raise RecipientNotInUnit()

    package = Package(
        building_id=building_id,
        unit_id=unit.id,
        unit=unit,
        recipient_user_id=data.recipient_user_id,
        carrier=data.carrier or None,
        tracking_code=data.tracking_code or None,
        description=data.description or None,
        status=states.RECEIVED,
        received_by_user_id=actor.id,
        received_at=_now(),
    )
    db.add(package)
    db.flush()  # genera el id para el log
    log_activity(
        db,
        actor=actor,
        building_id=building_id,
        entity_type=ENTITY_TYPE,
        entity_id=package.id,
        action="package.registered",
        unit_id=unit.id,
        from_status=None,
        to_status=states.RECEIVED,
        metadata={"carrier": package.carrier, "description": package.description},
    )
    if resident_ids:
        _mark_notified(db, background_tasks, package, resident_ids)

    db.commit()
    db.refresh(package)
    return package


def deliver_package(
    db: Session,
    background_tasks: BackgroundTasks,
    *,
    actor: User,
    building_id: uuid.UUID,
    package_id: uuid.UUID,
    picked_up_by: str,
) -> Package:
    """Marca el paquete como entregado. 409 si ya estaba entregado o devuelto."""
    package = _get_package(db, building_id, package_id, for_update=True)
    states.assert_transition(package.status, states.DELIVERED)

    previous = package.status
    delivered_at = _now()
    package.status = states.DELIVERED
    package.picked_up_by = picked_up_by
    package.delivered_at = delivered_at
    package.delivered_by_user_id = actor.id
    log_activity(
        db,
        actor=actor,
        building_id=building_id,
        entity_type=ENTITY_TYPE,
        entity_id=package.id,
        action="package.delivered",
        unit_id=package.unit_id,
        from_status=previous,
        to_status=states.DELIVERED,
        metadata={"picked_up_by": picked_up_by, "delivered_at": delivered_at.isoformat()},
    )
    notify(
        db,
        background_tasks,
        user_ids=_unit_resident_ids(db, package.unit),
        type="package.delivered",
        payload={"package_id": str(package.id), "unit_code": package.unit.code},
    )

    db.commit()
    db.refresh(package)
    return package


def list_packages(
    db: Session,
    *,
    actor: User,
    building_id: uuid.UUID,
    resident_unit_ids: Sequence[uuid.UUID],
    status: str | None = None,
    unit_id: uuid.UUID | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Package], int]:
    """Paquetes del edificio, del más nuevo al más viejo.

    - `admin` y `reception`: todo el edificio.
    - `resident`: solo sus unidades. Pedir una unidad de otro vecino: 403.
    - `unit_id` de otro edificio: 404.
    """
    if unit_id is not None:
        _get_unit(db, building_id, unit_id)
        if actor.role == "resident" and unit_id not in resident_unit_ids:
            raise Forbidden()

    query = select(Package).where(Package.building_id == building_id)
    if actor.role == "resident":
        if not resident_unit_ids:
            return [], 0
        query = query.where(Package.unit_id.in_(resident_unit_ids))
    if status is not None:
        query = query.where(Package.status == status)
    if unit_id is not None:
        query = query.where(Package.unit_id == unit_id)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(Package.received_at.desc(), Package.id.desc()).limit(limit).offset(offset)
    ).all()
    return list(rows), total


def get_package(
    db: Session,
    *,
    actor: User,
    building_id: uuid.UUID,
    resident_unit_ids: Sequence[uuid.UUID],
    package_id: uuid.UUID,
) -> Package:
    """Detalle de un paquete. Un residente solo ve los de sus unidades (si no, 404)."""
    package = _get_package(db, building_id, package_id)
    if actor.role == "resident" and package.unit_id not in resident_unit_ids:
        raise NotFound()
    return package
