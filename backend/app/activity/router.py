"""Endpoint de consulta del registro de actividad (lo usa la ficha de unidad)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.activity.models import ActivityLog
from app.activity.schemas import ActivityLogPage, ActivityLogRead, EntityType
from app.api.deps import get_current_user
from app.buildings.models import Unit, UnitResident
from app.core.db import get_db
from app.core.errors import Forbidden, NotFound
from app.users.models import User

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("", response_model=ActivityLogPage)
def list_activity(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    unit_id: uuid.UUID | None = None,
    entity_type: EntityType | None = None,
    entity_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ActivityLogPage:
    """Lista eventos del edificio del usuario, del más nuevo al más viejo.

    - `admin` y `reception`: ven todo su edificio.
    - `resident`: solo ve eventos de sus unidades activas (`unit_residents`).
    - Si `unit_id` pertenece a otro edificio, responde 404 (no revela existencia).
    - Si un `resident` pide un `unit_id` de otro vecino del mismo edificio, responde 403.
    """
    building_id = current_user.building_id

    if unit_id is not None:
        unit_exists = db.scalar(
            select(Unit.id).where(Unit.id == unit_id, Unit.building_id == building_id)
        )
        if unit_exists is None:
            raise NotFound()

    query = select(ActivityLog).where(ActivityLog.building_id == building_id)

    if current_user.role == "resident":
        resident_unit_ids = list(
            db.scalars(
                select(UnitResident.unit_id).where(
                    UnitResident.user_id == current_user.id,
                    UnitResident.building_id == building_id,
                    UnitResident.status == "active",
                )
            ).all()
        )
        if unit_id is not None and unit_id not in resident_unit_ids:
            raise Forbidden()
        if not resident_unit_ids:
            return ActivityLogPage(items=[], total=0, limit=limit, offset=offset)
        query = query.where(ActivityLog.unit_id.in_(resident_unit_ids))

    if unit_id is not None:
        query = query.where(ActivityLog.unit_id == unit_id)
    if entity_type is not None:
        query = query.where(ActivityLog.entity_type == entity_type)
    if entity_id is not None:
        query = query.where(ActivityLog.entity_id == entity_id)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return ActivityLogPage(
        items=[ActivityLogRead.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
