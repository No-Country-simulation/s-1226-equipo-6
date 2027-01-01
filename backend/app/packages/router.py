"""Endpoints de paquetes (`/api/v1/packages`). La lógica vive en `service.py`."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import (
    get_current_building,
    get_current_user,
    get_resident_unit_ids,
    require_role,
)
from app.packages import service
from app.packages.schemas import (
    PackageCreate,
    PackageDeliver,
    PackagePage,
    PackageRead,
    PackageStatus,
)
from app.users.models import User

router = APIRouter(prefix="/packages", tags=["packages"])

Staff = Annotated[User, Depends(require_role("admin", "reception"))]
Db = Annotated[Session, Depends(get_db)]
BuildingId = Annotated[uuid.UUID, Depends(get_current_building)]
ResidentUnits = Annotated[list[uuid.UUID], Depends(get_resident_unit_ids)]

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "El paquete o la unidad no existe o es de otro edificio."}
}
_FORBIDDEN: dict[int | str, dict[str, Any]] = {
    403: {"description": "El rol no puede hacer esta acción (FORBIDDEN_ROLE)."}
}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PackageRead,
    responses={
        **_FORBIDDEN,
        **_NOT_FOUND,
        409: {"description": "UNIT_INACTIVE: la unidad está inactiva."},
        422: {"description": "RECIPIENT_NOT_IN_UNIT o datos inválidos."},
    },
)
def register_package(
    payload: PackageCreate,
    background_tasks: BackgroundTasks,
    db: Db,
    current_user: Staff,
    building_id: BuildingId,
) -> PackageRead:
    """Registra un paquete para una unidad (recepción o admin).

    El servidor pone el estado (`received`) y avisa a los residentes de la unidad:
    si hay alguno activo, el paquete queda `notified`.
    """
    package = service.register_package(
        db, background_tasks, actor=current_user, building_id=building_id, data=payload
    )
    return PackageRead.model_validate(package)


@router.get("", response_model=PackagePage, responses={**_FORBIDDEN, **_NOT_FOUND})
def list_packages(
    db: Db,
    current_user: Annotated[User, Depends(get_current_user)],
    building_id: BuildingId,
    resident_unit_ids: ResidentUnits,
    status: PackageStatus | None = None,
    unit_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PackagePage:
    """Lista paquetes. Recepción y admin ven todo el edificio; el residente, sus unidades."""
    rows, total = service.list_packages(
        db,
        actor=current_user,
        building_id=building_id,
        resident_unit_ids=resident_unit_ids,
        status=status,
        unit_id=unit_id,
        limit=limit,
        offset=offset,
    )
    return PackagePage(
        items=[PackageRead.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{package_id}", response_model=PackageRead, responses=_NOT_FOUND)
def get_package(
    package_id: uuid.UUID,
    db: Db,
    current_user: Annotated[User, Depends(get_current_user)],
    building_id: BuildingId,
    resident_unit_ids: ResidentUnits,
) -> PackageRead:
    """Detalle de un paquete. Un residente solo ve los de sus unidades."""
    package = service.get_package(
        db,
        actor=current_user,
        building_id=building_id,
        resident_unit_ids=resident_unit_ids,
        package_id=package_id,
    )
    return PackageRead.model_validate(package)


@router.post(
    "/{package_id}/deliver",
    response_model=PackageRead,
    responses={
        **_FORBIDDEN,
        **_NOT_FOUND,
        409: {
            "description": (
                "PACKAGE_ALREADY_DELIVERED si ya se entregó; "
                "INVALID_STATE_TRANSITION si fue devuelto."
            )
        },
    },
)
def deliver_package(
    package_id: uuid.UUID,
    payload: PackageDeliver,
    background_tasks: BackgroundTasks,
    db: Db,
    current_user: Staff,
    building_id: BuildingId,
) -> PackageRead:
    """Marca el paquete como entregado y guarda quién lo retiró (recepción o admin)."""
    package = service.deliver_package(
        db,
        background_tasks,
        actor=current_user,
        building_id=building_id,
        package_id=package_id,
        picked_up_by=payload.picked_up_by,
    )
    return PackageRead.model_validate(package)
