"""Función única para dejar registrado quién hizo qué, cuándo y sobre qué.

Cómo se usa desde un servicio (ejemplo con paquetes, BE-08):

    package.status = "delivered"
    log_activity(
        db,
        actor=current_user,
        building_id=package.building_id,
        entity_type="package",
        entity_id=package.id,
        action="package.delivered",
        unit_id=package.unit_id,
        from_status="notified",
        to_status="delivered",
        metadata={"picked_up_by": "titular"},
    )
    db.commit()  # el servicio hace commit: el cambio y el log se guardan juntos

`log_activity()` NO hace commit. Usa la misma transacción que el cambio de estado:
si uno falla, fallan los dos.
"""

import re
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.activity.models import ENTITY_TYPES, ActivityLog
from app.users.models import User

# Formato `<entidad>.<verbo_en_pasado>`, ej. package.delivered, visit.checked_in.
ACTION_PATTERN = re.compile(r"^[a-z][a-z_]*\.[a-z][a-z_]*$")


def log_activity(
    db: Session,
    *,
    actor: User | None,
    building_id: uuid.UUID,
    entity_type: str,
    entity_id: uuid.UUID,
    action: str,
    unit_id: uuid.UUID | None = None,
    from_status: str | None = None,
    to_status: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> ActivityLog:
    """Agrega un evento a `activity_log` dentro de la transacción actual, sin commit.

    Args:
        db: sesión del request; la misma que usa el cambio de estado.
        actor: usuario que hizo la acción, o `None` si la hizo el sistema
            (transiciones automáticas). Con `None` se guarda `actor_type='system'`.
        building_id: edificio del recurso. Tiene que coincidir con el del actor.
        entity_type: uno de `ENTITY_TYPES` (package, visit, visitor, service_request,
            reservation).
        entity_id: id del recurso afectado.
        action: `<entidad>.<verbo_en_pasado>`, ej. `package.delivered`.
        unit_id: unidad relacionada, si hay. Alimenta la ficha de unidad.
        from_status: estado anterior (None si el recurso se acaba de crear).
        to_status: estado nuevo.
        metadata: solo los datos necesarios de la transición. Nunca datos personales
            de visitantes (nombre, documento, teléfono): esta tabla no se anonimiza (D-08).

    Returns:
        La fila creada, ya enviada a la base con `flush()` (tiene `id` y `created_at`),
        pero sin confirmar.

    Raises:
        ValueError: si `action` o `entity_type` no son válidos, o si el actor es de
            otro edificio. Son errores de programación, no del usuario.
    """
    if not ACTION_PATTERN.fullmatch(action):
        raise ValueError(
            f"action inválida: {action!r}. Formato esperado: '<entidad>.<verbo_en_pasado>'."
        )
    if entity_type not in ENTITY_TYPES:
        raise ValueError(f"entity_type inválido: {entity_type!r}. Valores: {ENTITY_TYPES}.")
    if actor is not None and actor.building_id != building_id:
        raise ValueError("El actor pertenece a otro edificio que el recurso.")

    entry = ActivityLog(
        building_id=building_id,
        actor_type="system" if actor is None else "user",
        actor_user_id=None if actor is None else actor.id,
        unit_id=unit_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        from_status=from_status,
        to_status=to_status,
        metadata_=metadata or {},
    )
    db.add(entry)
    db.flush()
    return entry
