"""Tests de BE-08: módulo de paquetes (registrar, avisar, entregar y listar)."""

import uuid
from collections.abc import Callable, Generator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activity.models import ActivityLog
from app.buildings.models import Building, Unit, UnitResident
from app.core.deps import get_current_user
from app.core.errors import Conflict
from app.main import app
from app.organizations.models import Organization
from app.packages import service as package_service
from app.packages.models import Package
from app.packages.states import STATUSES, TRANSITIONS, assert_transition
from app.seed import seed_database
from app.users.models import User

CSRF = {"X-Requested-With": "ediflow"}


@dataclass
class World:
    """Edificio A con dos unidades con residente y una vacía; edificio B aparte."""

    building: Building
    unit: Unit
    neighbor_unit: Unit
    empty_unit: Unit
    admin: User
    reception: User
    resident: User
    neighbor: User
    other_building: Building
    other_unit: Unit
    other_reception: User


def _user(db: Session, building: Building, role: str, name: str) -> User:
    user = User(
        building_id=building.id,
        email=f"{role}-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash="x",
        full_name=name,
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def _building(db: Session, org: Organization, name: str) -> Building:
    building = Building(
        organization_id=org.id,
        name=name,
        address_line="Calle Falsa 123",
        city="Buenos Aires",
        country_code="AR",
        locale="",
        timezone="",
    )
    db.add(building)
    db.flush()
    return building


def _unit(db: Session, building: Building, code: str, resident: User | None = None) -> Unit:
    unit = Unit(building_id=building.id, code=code)
    db.add(unit)
    db.flush()
    if resident is not None:
        db.add(
            UnitResident(
                building_id=building.id,
                unit_id=unit.id,
                user_id=resident.id,
                relation_type="owner",
                is_primary_contact=True,
            )
        )
        db.flush()
    return unit


@pytest.fixture()
def world(db_session: Session) -> World:
    org = Organization(name="Administradora Demo")
    db_session.add(org)
    db_session.flush()

    building = _building(db_session, org, "Torre A")
    admin = _user(db_session, building, "admin", "Admin A")
    reception = _user(db_session, building, "reception", "Recepción A")
    resident = _user(db_session, building, "resident", "Lucía Gómez")
    neighbor = _user(db_session, building, "resident", "Vecino 5C")
    unit = _unit(db_session, building, "4B", resident)
    neighbor_unit = _unit(db_session, building, "5C", neighbor)
    empty_unit = _unit(db_session, building, "9Z")

    other_building = _building(db_session, org, "Torre B")
    other_reception = _user(db_session, other_building, "reception", "Recepción B")
    other_unit = _unit(db_session, other_building, "1A")

    # Libera el SAVEPOINT del test; todo se revierte igual al final (db_session).
    db_session.commit()
    return World(
        building,
        unit,
        neighbor_unit,
        empty_unit,
        admin,
        reception,
        resident,
        neighbor,
        other_building,
        other_unit,
        other_reception,
    )


@pytest.fixture()
def login_as() -> Generator[Callable[[User], None], None, None]:
    """`login_as(user)` hace que los pedidos siguientes vengan de ese usuario."""

    def _login(user: User) -> None:
        app.dependency_overrides[get_current_user] = lambda: user

    yield _login
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture()
def sent(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Captura las llamadas a notify() que hace el service."""
    calls: list[dict[str, Any]] = []

    def _fake_notify(_db: Session, _bg: Any, **kwargs: Any) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(package_service, "notify", _fake_notify)
    return calls


def _register(client: TestClient, unit: Unit, **extra: Any) -> Any:
    body = {"unit_id": str(unit.id), "carrier": "Andreani", "description": "Caja", **extra}
    return client.post("/api/v1/packages", json=body, headers=CSRF)


def _deliver(client: TestClient, package_id: str, picked_up_by: str = "Lucía Gómez") -> Any:
    return client.post(
        f"/api/v1/packages/{package_id}/deliver",
        json={"picked_up_by": picked_up_by},
        headers=CSRF,
    )


def _logs(db: Session, package_id: str) -> list[ActivityLog]:
    return list(
        db.scalars(
            select(ActivityLog)
            .where(ActivityLog.entity_id == uuid.UUID(package_id))
            .order_by(ActivityLog.created_at)
        ).all()
    )


# --- Flujo completo ---------------------------------------------------------------------


def test_full_flow_register_notify_deliver(
    client: TestClient,
    db_session: Session,
    world: World,
    login_as: Callable[[User], None],
    sent: list[dict[str, Any]],
) -> None:
    login_as(world.reception)
    response = _register(client, world.unit, tracking_code="AR123")
    assert response.status_code == 201, response.text
    package = response.json()
    assert package["status"] == "notified"
    assert package["unit_code"] == "4B"
    assert package["building_id"] == str(world.building.id)
    assert package["received_by_user_id"] == str(world.reception.id)
    assert package["received_at"] is not None
    assert package["notified_at"] is not None
    assert sent[0]["type"] == "package.notified"
    assert sent[0]["user_ids"] == [world.resident.id]

    # El residente lo ve en su lista y en el detalle.
    login_as(world.resident)
    listing = client.get("/api/v1/packages").json()
    assert [item["id"] for item in listing["items"]] == [package["id"]]
    assert client.get(f"/api/v1/packages/{package['id']}").status_code == 200

    # Recepción lo entrega.
    login_as(world.reception)
    response = _deliver(client, package["id"])
    assert response.status_code == 200, response.text
    delivered = response.json()
    assert delivered["status"] == "delivered"
    assert delivered["picked_up_by"] == "Lucía Gómez"
    assert delivered["delivered_by_user_id"] == str(world.reception.id)
    assert delivered["delivered_at"] is not None
    assert sent[-1]["type"] == "package.delivered"
    assert sent[-1]["user_ids"] == [world.resident.id]

    # Cada cambio de estado dejó una línea en activity_log.
    logs = _logs(db_session, package["id"])
    assert [(log.action, log.from_status, log.to_status) for log in logs] == [
        ("package.registered", None, "received"),
        ("package.notified", "received", "notified"),
        ("package.delivered", "notified", "delivered"),
    ]
    assert logs[0].actor_user_id == world.reception.id
    assert logs[0].metadata_ == {"carrier": "Andreani", "description": "Caja"}
    assert logs[1].actor_type == "system"
    assert logs[2].metadata_["picked_up_by"] == "Lucía Gómez"
    assert all(log.unit_id == world.unit.id for log in logs)


def test_admin_can_register_and_deliver(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.admin)
    package = _register(client, world.unit).json()
    assert _deliver(client, package["id"]).status_code == 200


def test_unit_without_residents_stays_received_and_can_be_delivered(
    client: TestClient,
    db_session: Session,
    world: World,
    login_as: Callable[[User], None],
    sent: list[dict[str, Any]],
) -> None:
    login_as(world.reception)
    package = _register(client, world.empty_unit).json()
    assert package["status"] == "received"
    assert package["notified_at"] is None
    assert sent == []

    assert _deliver(client, package["id"]).json()["status"] == "delivered"
    logs = _logs(db_session, package["id"])
    assert [(log.from_status, log.to_status) for log in logs] == [
        (None, "received"),
        ("received", "delivered"),
    ]


# --- 409: entregas inválidas -----------------------------------------------------------


def test_deliver_twice_returns_409(
    client: TestClient,
    db_session: Session,
    world: World,
    login_as: Callable[[User], None],
    sent: list[Any],
) -> None:
    login_as(world.reception)
    package = _register(client, world.unit).json()
    assert _deliver(client, package["id"]).status_code == 200

    response = _deliver(client, package["id"], "Otra persona")
    assert response.status_code == 409
    assert response.json() == {
        "detail": "El paquete ya fue entregado.",
        "code": "PACKAGE_ALREADY_DELIVERED",
    }
    # La segunda entrega no cambió nada ni dejó otra línea en el log.
    assert len(_logs(db_session, package["id"])) == 3
    again = client.get(f"/api/v1/packages/{package['id']}").json()
    assert again["picked_up_by"] == "Lucía Gómez"


def test_deliver_returned_package_returns_invalid_transition(
    client: TestClient,
    db_session: Session,
    world: World,
    login_as: Callable[[User], None],
    sent: list[Any],
) -> None:
    login_as(world.reception)
    package_id = _register(client, world.unit).json()["id"]
    package = db_session.get(Package, uuid.UUID(package_id))
    assert package is not None
    package.status = "returned"
    package.returned_at = datetime.now(UTC)
    db_session.commit()

    response = _deliver(client, package_id)
    assert response.status_code == 409
    assert response.json()["code"] == "INVALID_STATE_TRANSITION"


# --- Permisos y aislamiento ------------------------------------------------------------


def test_resident_only_sees_packages_of_their_units(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.reception)
    mine = _register(client, world.unit).json()
    neighbors = _register(client, world.neighbor_unit).json()

    login_as(world.resident)
    listing = client.get("/api/v1/packages").json()
    assert listing["total"] == 1
    assert [item["id"] for item in listing["items"]] == [mine["id"]]
    # El paquete del vecino no existe para él (404, no 403).
    assert client.get(f"/api/v1/packages/{neighbors['id']}").status_code == 404
    # Filtrar por la unidad del vecino: 403, igual que GET /activity.
    forbidden = client.get("/api/v1/packages", params={"unit_id": str(world.neighbor_unit.id)})
    assert forbidden.status_code == 403

    # Recepción ve los dos.
    login_as(world.reception)
    assert client.get("/api/v1/packages").json()["total"] == 2


def test_resident_cannot_register_or_deliver(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.reception)
    package = _register(client, world.unit).json()

    login_as(world.resident)
    assert _register(client, world.unit).json()["code"] == "FORBIDDEN_ROLE"
    response = _deliver(client, package["id"])
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN_ROLE"


def test_package_from_other_building_returns_404(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.other_reception)
    foreign = _register(client, world.other_unit).json()

    login_as(world.reception)
    assert client.get(f"/api/v1/packages/{foreign['id']}").status_code == 404
    response = _deliver(client, foreign["id"])
    assert response.status_code == 404
    assert response.json()["code"] == "RESOURCE_NOT_FOUND"
    assert client.get("/api/v1/packages").json()["total"] == 0
    # Tampoco se puede registrar ni filtrar con una unidad de otro edificio.
    assert _register(client, world.other_unit).status_code == 404
    listing = client.get("/api/v1/packages", params={"unit_id": str(world.other_unit.id)})
    assert listing.status_code == 404


def test_unknown_package_returns_404(
    client: TestClient, world: World, login_as: Callable[[User], None]
) -> None:
    login_as(world.reception)
    assert _deliver(client, str(uuid.uuid4())).status_code == 404


def test_requires_session_and_csrf_header(
    client: TestClient, world: World, login_as: Callable[[User], None]
) -> None:
    assert client.get("/api/v1/packages").status_code == 401
    login_as(world.reception)
    response = client.post("/api/v1/packages", json={"unit_id": str(world.unit.id)})
    assert response.status_code == 403
    assert response.json()["code"] == "CSRF_HEADER_MISSING"


# --- Validaciones al registrar y entregar ----------------------------------------------


def test_recipient_must_be_resident_of_the_unit(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.reception)
    response = _register(client, world.unit, recipient_user_id=str(world.neighbor.id))
    assert response.status_code == 422
    assert response.json()["code"] == "RECIPIENT_NOT_IN_UNIT"

    ok = _register(client, world.unit, recipient_user_id=str(world.resident.id))
    assert ok.status_code == 201
    assert ok.json()["recipient_user_id"] == str(world.resident.id)


def test_inactive_unit_is_rejected(
    client: TestClient, db_session: Session, world: World, login_as: Callable[[User], None]
) -> None:
    world.unit.status = "inactive"
    db_session.commit()
    login_as(world.reception)
    response = _register(client, world.unit)
    assert response.status_code == 409
    assert response.json()["code"] == "UNIT_INACTIVE"


def test_server_sets_status_and_building(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.reception)
    response = _register(client, world.unit, status="delivered")
    assert response.status_code == 422  # el cliente no puede mandar el estado
    response = _register(client, world.unit, building_id=str(world.other_building.id))
    assert response.status_code == 422  # ni el edificio


@pytest.mark.parametrize("picked_up_by", ["", "   "])
def test_deliver_requires_picked_up_by(
    client: TestClient,
    world: World,
    login_as: Callable[[User], None],
    sent: list[Any],
    picked_up_by: str,
) -> None:
    login_as(world.reception)
    package = _register(client, world.unit).json()
    response = _deliver(client, package["id"], picked_up_by)
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "picked_up_by"


# --- Filtros y paginación --------------------------------------------------------------


def test_list_filters_and_pagination(
    client: TestClient, world: World, login_as: Callable[[User], None], sent: list[Any]
) -> None:
    login_as(world.reception)
    first = _register(client, world.unit).json()
    _register(client, world.unit)
    _register(client, world.neighbor_unit)
    _deliver(client, first["id"])

    def total(**params: str) -> int:
        return int(client.get("/api/v1/packages", params=params).json()["total"])

    assert total() == 3
    assert total(status="delivered") == 1
    assert total(status="notified") == 2
    assert total(unit_id=str(world.unit.id)) == 2
    assert total(unit_id=str(world.unit.id), status="notified") == 1
    assert client.get("/api/v1/packages", params={"status": "lost"}).status_code == 422

    page = client.get("/api/v1/packages", params={"limit": 2, "offset": 2}).json()
    assert (page["total"], page["limit"], page["offset"], len(page["items"])) == (3, 2, 2, 1)


def test_resident_without_units_sees_empty_list(
    client: TestClient, db_session: Session, world: World, login_as: Callable[[User], None]
) -> None:
    lonely = _user(db_session, world.building, "resident", "Sin unidad")
    db_session.commit()
    login_as(lonely)
    assert client.get("/api/v1/packages").json() == {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0,
    }


# --- Transiciones ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("current", "target"),
    [(c, t) for c in STATUSES for t in STATUSES if t in TRANSITIONS[c]],
)
def test_valid_transitions(current: str, target: str) -> None:
    assert_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [(c, t) for c in STATUSES for t in STATUSES if t not in TRANSITIONS[c]],
)
def test_invalid_transitions(current: str, target: str) -> None:
    with pytest.raises(Conflict) as exc:
        assert_transition(current, target)
    expected = "PACKAGE_ALREADY_DELIVERED" if current == target == "delivered" else None
    assert exc.value.code == (expected or "INVALID_STATE_TRANSITION")


def test_terminal_states_have_no_exit() -> None:
    assert TRANSITIONS["delivered"] == frozenset()
    assert TRANSITIONS["returned"] == frozenset()


# --- Seed -----------------------------------------------------------------------------


def test_seed_creates_demo_packages_once(db_session: Session) -> None:
    seed_database(db_session, env="development")
    packages = list(db_session.scalars(select(Package)).all())
    assert len(packages) == 12
    statuses = sorted(p.status for p in packages)
    assert statuses.count("delivered") == 4
    assert statuses.count("notified") == 8
    assert db_session.scalars(select(ActivityLog).where(ActivityLog.entity_type == "package")).all()

    seed_database(db_session, env="development")
    assert len(db_session.scalars(select(Package)).all()) == 12
