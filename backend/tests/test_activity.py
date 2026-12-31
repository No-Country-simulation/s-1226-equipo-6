"""Tests de BE-03: modelo ActivityLog, log_activity(), GET /api/v1/activity y notify()."""

import uuid
from collections.abc import Generator
from dataclasses import dataclass

import pytest
from fastapi import BackgroundTasks
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.activity.models import ActivityLog, ActivityLogIsInsertOnly
from app.buildings.models import Building, Unit, UnitResident
from app.core.deps import get_current_user
from app.main import app
from app.notifications.service import notify
from app.organizations.models import Organization
from app.shared.audit import log_activity
from app.users.models import User


@dataclass
class World:
    """Dos edificios con una unidad y un usuario admin cada uno."""

    building: Building
    unit: Unit
    admin: User
    other_building: Building
    other_unit: Unit
    other_admin: User


def _make_building(db: Session, org: Organization, name: str) -> tuple[Building, Unit, User]:
    building = Building(
        organization_id=org.id,
        name=name,
        address_line="Calle Falsa 123",
        city="Buenos Aires",
        country_code="AR",
        locale="es-AR",
        timezone="America/Argentina/Buenos_Aires",
    )
    db.add(building)
    db.flush()
    unit = Unit(building_id=building.id, code="4B")
    admin = User(
        building_id=building.id,
        email=f"admin-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash="x",
        full_name=f"Admin {name}",
        role="admin",
    )
    db.add_all([unit, admin])
    db.flush()
    return building, unit, admin


@pytest.fixture()
def world(db_session: Session) -> World:
    org = Organization(name="Administradora Demo")
    db_session.add(org)
    db_session.flush()
    building, unit, admin = _make_building(db_session, org, "Torre A")
    other_building, other_unit, other_admin = _make_building(db_session, org, "Torre B")
    # Commit libera el SAVEPOINT del test: así un rollback dentro del test no borra
    # estos datos. Igual se revierten al final por el fixture db_session.
    db_session.commit()
    return World(building, unit, admin, other_building, other_unit, other_admin)


def _count_logs(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(ActivityLog)) or 0


# log_activity()


def test_log_activity_creates_row_with_user_actor(db_session: Session, world: World) -> None:
    entity_id = uuid.uuid4()

    entry = log_activity(
        db_session,
        actor=world.admin,
        building_id=world.building.id,
        entity_type="package",
        entity_id=entity_id,
        action="package.delivered",
        unit_id=world.unit.id,
        from_status="notified",
        to_status="delivered",
        metadata={"picked_up_by": "titular"},
    )

    assert entry.id is not None
    assert entry.created_at is not None
    assert entry.actor_type == "user"
    assert entry.actor_user_id == world.admin.id
    assert entry.metadata_ == {"picked_up_by": "titular"}
    stored = db_session.get(ActivityLog, entry.id)
    assert stored is not None and stored.action == "package.delivered"


def test_log_activity_without_actor_is_system(db_session: Session, world: World) -> None:
    entry = log_activity(
        db_session,
        actor=None,
        building_id=world.building.id,
        entity_type="visit",
        entity_id=uuid.uuid4(),
        action="visit.expired",
        from_status="pre_authorized",
        to_status="expired",
    )

    assert entry.actor_type == "system"
    assert entry.actor_user_id is None
    assert entry.metadata_ == {}


def test_log_activity_does_not_commit(
    db_session: Session, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _fail_commit() -> None:
        raise AssertionError("log_activity() no debe hacer commit")

    monkeypatch.setattr(db_session, "commit", _fail_commit)

    log_activity(
        db_session,
        actor=world.admin,
        building_id=world.building.id,
        entity_type="package",
        entity_id=uuid.uuid4(),
        action="package.registered",
        to_status="received",
    )


def test_if_state_change_fails_log_is_not_saved(db_session: Session, world: World) -> None:
    """El cambio de estado y el log van en la misma transacción: fallan juntos."""
    unit = world.unit
    logs_before = _count_logs(db_session)

    # Simula un servicio: cambio de estado inválido (viola el CHECK de units.status),
    # su log y el commit. El error puede saltar en el flush de log_activity() o en
    # el commit; en los dos casos no tiene que quedar nada guardado.
    with pytest.raises(IntegrityError):
        unit.status = "estado_que_no_existe"
        log_activity(
            db_session,
            actor=world.admin,
            building_id=world.building.id,
            entity_type="package",
            entity_id=uuid.uuid4(),
            action="package.delivered",
            unit_id=unit.id,
        )
        db_session.commit()
    db_session.rollback()

    assert _count_logs(db_session) == logs_before
    db_session.refresh(unit)
    assert unit.status == "active"


def test_if_log_fails_state_change_is_not_saved(db_session: Session, world: World) -> None:
    unit = world.unit
    unit.status = "inactive"

    with pytest.raises(IntegrityError):
        # unit_id inexistente: falla la FK del log.
        log_activity(
            db_session,
            actor=world.admin,
            building_id=world.building.id,
            entity_type="package",
            entity_id=uuid.uuid4(),
            action="package.delivered",
            unit_id=uuid.uuid4(),
        )
    db_session.rollback()

    db_session.refresh(unit)
    assert unit.status == "active"


@pytest.mark.parametrize(
    "action",
    ["package", "Package.Delivered", "package delivered", "package.delivered.again", ".x"],
)
def test_log_activity_rejects_bad_action(db_session: Session, world: World, action: str) -> None:
    with pytest.raises(ValueError, match="action"):
        log_activity(
            db_session,
            actor=world.admin,
            building_id=world.building.id,
            entity_type="package",
            entity_id=uuid.uuid4(),
            action=action,
        )


def test_log_activity_rejects_bad_entity_type(db_session: Session, world: World) -> None:
    with pytest.raises(ValueError, match="entity_type"):
        log_activity(
            db_session,
            actor=world.admin,
            building_id=world.building.id,
            entity_type="paquete",
            entity_id=uuid.uuid4(),
            action="package.delivered",
        )


def test_log_activity_rejects_actor_from_other_building(db_session: Session, world: World) -> None:
    with pytest.raises(ValueError, match="otro edificio"):
        log_activity(
            db_session,
            actor=world.other_admin,
            building_id=world.building.id,
            entity_type="package",
            entity_id=uuid.uuid4(),
            action="package.delivered",
        )


def test_activity_log_cannot_be_updated(db_session: Session, world: World) -> None:
    entry = log_activity(
        db_session,
        actor=world.admin,
        building_id=world.building.id,
        entity_type="package",
        entity_id=uuid.uuid4(),
        action="package.registered",
    )
    entry.action = "package.delivered"

    with pytest.raises(ActivityLogIsInsertOnly):
        db_session.flush()
    db_session.rollback()


def test_activity_log_cannot_be_deleted(db_session: Session, world: World) -> None:
    entry = log_activity(
        db_session,
        actor=world.admin,
        building_id=world.building.id,
        entity_type="package",
        entity_id=uuid.uuid4(),
        action="package.registered",
    )
    db_session.delete(entry)

    with pytest.raises(ActivityLogIsInsertOnly):
        db_session.flush()
    db_session.rollback()


# GET /api/v1/activity


@pytest.fixture()
def as_admin(world: World) -> Generator[None, None, None]:
    app.dependency_overrides[get_current_user] = lambda: world.admin
    try:
        yield
    finally:
        app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture()
def seeded_logs(db_session: Session, world: World) -> list[ActivityLog]:
    """3 eventos en Torre A (2 de la unidad, 1 sin unidad) y 1 en Torre B."""
    package_id = uuid.uuid4()
    entries = [
        log_activity(
            db_session,
            actor=world.admin,
            building_id=world.building.id,
            entity_type="package",
            entity_id=package_id,
            action="package.registered",
            unit_id=world.unit.id,
            to_status="received",
        ),
        log_activity(
            db_session,
            actor=world.admin,
            building_id=world.building.id,
            entity_type="package",
            entity_id=package_id,
            action="package.delivered",
            unit_id=world.unit.id,
            from_status="received",
            to_status="delivered",
        ),
        log_activity(
            db_session,
            actor=None,
            building_id=world.building.id,
            entity_type="reservation",
            entity_id=uuid.uuid4(),
            action="reservation.released",
        ),
        log_activity(
            db_session,
            actor=world.other_admin,
            building_id=world.other_building.id,
            entity_type="package",
            entity_id=uuid.uuid4(),
            action="package.registered",
            unit_id=world.other_unit.id,
        ),
    ]
    db_session.commit()
    return entries


def test_list_activity_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/activity")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


@pytest.mark.usefixtures("as_admin")
def test_list_activity_only_shows_own_building(
    client: TestClient, world: World, seeded_logs: list[ActivityLog]
) -> None:
    response = client.get("/api/v1/activity")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert {item["building_id"] for item in body["items"]} == {str(world.building.id)}
    # Del más nuevo al más viejo.
    assert [item["action"] for item in body["items"]] == [
        "reservation.released",
        "package.delivered",
        "package.registered",
    ]
    first = body["items"][1]
    assert first["metadata"] == {}
    assert first["from_status"] == "received"
    assert first["to_status"] == "delivered"
    assert first["created_at"].endswith(("Z", "+00:00"))


@pytest.mark.usefixtures("as_admin", "seeded_logs")
def test_list_activity_filters_by_unit(client: TestClient, world: World) -> None:
    response = client.get("/api/v1/activity", params={"unit_id": str(world.unit.id)})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert {item["unit_id"] for item in body["items"]} == {str(world.unit.id)}


@pytest.mark.usefixtures("as_admin", "seeded_logs")
def test_list_activity_filters_by_entity_type(client: TestClient) -> None:
    response = client.get("/api/v1/activity", params={"entity_type": "reservation"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["actor_type"] == "system"


@pytest.mark.usefixtures("as_admin")
def test_list_activity_filters_by_entity_id(
    client: TestClient, seeded_logs: list[ActivityLog]
) -> None:
    package_id = seeded_logs[0].entity_id
    response = client.get("/api/v1/activity", params={"entity_id": str(package_id)})

    assert response.status_code == 200
    assert response.json()["total"] == 2


@pytest.mark.usefixtures("as_admin", "seeded_logs")
def test_list_activity_paginates(client: TestClient) -> None:
    response = client.get("/api/v1/activity", params={"limit": 2, "offset": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["offset"] == 2
    assert len(body["items"]) == 1


@pytest.mark.usefixtures("as_admin", "seeded_logs")
def test_list_activity_unit_from_other_building_is_404(client: TestClient, world: World) -> None:
    response = client.get("/api/v1/activity", params={"unit_id": str(world.other_unit.id)})

    assert response.status_code == 404
    assert response.json()["code"] == "RESOURCE_NOT_FOUND"


@pytest.mark.usefixtures("as_admin")
@pytest.mark.parametrize(
    "params",
    [{"entity_type": "paquete"}, {"limit": 0}, {"limit": 101}, {"offset": -1}, {"unit_id": "x"}],
)
def test_list_activity_invalid_params_is_422(
    client: TestClient, params: dict[str, str | int]
) -> None:
    response = client.get("/api/v1/activity", params=params)

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_list_activity_resident_only_sees_own_active_units(
    db_session: Session,
    client: TestClient,
    world: World,
    seeded_logs: list[ActivityLog],
) -> None:
    neighbor_unit = Unit(building_id=world.building.id, code="5A")
    resident = User(
        building_id=world.building.id,
        email=f"res-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash="x",
        full_name="Residente 4B",
        role="resident",
    )
    db_session.add_all([neighbor_unit, resident])
    db_session.flush()
    db_session.add(
        UnitResident(
            building_id=world.building.id,
            unit_id=world.unit.id,
            user_id=resident.id,
            relation_type="tenant",
            status="active",
        )
    )
    log_activity(
        db_session,
        actor=world.admin,
        building_id=world.building.id,
        entity_type="package",
        entity_id=uuid.uuid4(),
        action="package.registered",
        unit_id=neighbor_unit.id,
    )
    db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: resident
    try:
        res_all = client.get("/api/v1/activity")
        assert res_all.status_code == 200
        body = res_all.json()
        assert body["total"] == 2
        assert {item["unit_id"] for item in body["items"]} == {str(world.unit.id)}

        res_neighbor = client.get("/api/v1/activity", params={"unit_id": str(neighbor_unit.id)})
        assert res_neighbor.status_code == 403
        assert res_neighbor.json()["code"] == "FORBIDDEN_ROLE"

        res_other_building = client.get(
            "/api/v1/activity", params={"unit_id": str(world.other_unit.id)}
        )
        assert res_other_building.status_code == 404
        assert res_other_building.json()["code"] == "RESOURCE_NOT_FOUND"
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_list_activity_resident_without_active_units_gets_empty_page(
    db_session: Session,
    client: TestClient,
    world: World,
    seeded_logs: list[ActivityLog],
) -> None:
    resident = User(
        building_id=world.building.id,
        email=f"res-empty-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash="x",
        full_name="Residente Sin Unidad",
        role="resident",
    )
    db_session.add(resident)
    db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: resident
    try:
        response = client.get("/api/v1/activity")
        assert response.status_code == 200
        assert response.json()["total"] == 0
        assert response.json()["items"] == []
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_list_activity_reception_can_view_building_activity(
    db_session: Session,
    client: TestClient,
    world: World,
    seeded_logs: list[ActivityLog],
) -> None:
    reception = User(
        building_id=world.building.id,
        email=f"rec-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash="x",
        full_name="Recepcion Torre A",
        role="reception",
    )
    db_session.add(reception)
    db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: reception
    try:
        response = client.get("/api/v1/activity")
        assert response.status_code == 200
        assert response.json()["total"] == 3
    finally:
        app.dependency_overrides.pop(get_current_user, None)


# ---------------------------------------------------------------------------
# notify() (contrato; BE-09 lo implementa)
# ---------------------------------------------------------------------------


def test_notify_contract_exists_and_does_nothing(db_session: Session) -> None:
    result = notify(  # type: ignore[func-returns-value]
        db_session,
        BackgroundTasks(),
        user_ids=[uuid.uuid4()],
        type="package.notified",
        payload={"unit_code": "4B"},
    )
    assert result is None
