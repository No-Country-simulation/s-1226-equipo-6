"""Tests de BE-04: login con cookie, /me, logout, permisos, CSRF y rate limit por IP."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

import httpx
import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.buildings.models import Building, Unit, UnitResident
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import (
    get_current_building,
    get_resident_unit_ids,
    require_role,
)
from app.core.errors import register_exception_handlers
from app.core.rate_limit import RateLimiter
from app.core.security import (
    JWT_ALGORITHM,
    SESSION_COOKIE_NAME,
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.organizations.models import Organization
from app.users.models import User

PASSWORD = "Clave-Segura-123"  # gitleaks:allow (contraseña de prueba)
CSRF = {"X-Requested-With": "ediflow"}


@dataclass
class World:
    """Un edificio con admin, recepción, un residente con unidad y un usuario inactivo."""

    building: Building
    unit: Unit
    admin: User
    reception: User
    resident: User
    inactive: User


def _user(db: Session, building: Building, role: str, *, status: str = "active") -> User:
    user = User(
        building_id=building.id,
        email=f"{role}-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash=hash_password(PASSWORD),
        full_name=f"Usuario {role}",
        role=role,
        status=status,
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture()
def world(db_session: Session) -> World:
    org = Organization(name="Administradora Demo")
    db_session.add(org)
    db_session.flush()
    building = Building(
        organization_id=org.id,
        name="Torre A",
        address_line="Calle Falsa 123",
        city="Buenos Aires",
        country_code="AR",
        locale="es-AR",
        timezone="America/Argentina/Buenos_Aires",
    )
    db_session.add(building)
    db_session.flush()
    unit = Unit(building_id=building.id, code="4B", floor="4")
    db_session.add(unit)
    db_session.flush()
    admin = _user(db_session, building, "admin")
    reception = _user(db_session, building, "reception")
    resident = _user(db_session, building, "resident")
    inactive = _user(db_session, building, "reception", status="inactive")
    db_session.add(
        UnitResident(
            building_id=building.id,
            unit_id=unit.id,
            user_id=resident.id,
            relation_type="owner",
        )
    )
    db_session.commit()
    return World(building, unit, admin, reception, resident, inactive)


def _login(client: TestClient, email: str, password: str = PASSWORD) -> httpx.Response:
    response: httpx.Response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}, headers=CSRF
    )
    return response


# security.py


def test_hash_and_verify_password() -> None:
    hashed = hash_password(PASSWORD)
    assert hashed != PASSWORD
    assert hashed.startswith("$argon2")
    assert verify_password(PASSWORD, hashed)
    assert not verify_password("otra", hashed)
    assert not verify_password(PASSWORD, None)
    assert not verify_password(PASSWORD, "no-es-un-hash")


def test_token_roundtrip_and_invalid_tokens() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id)
    assert decode_token(token) == user_id
    assert decode_token(token + "x") is None
    assert decode_token("basura") is None
    forged = jwt.encode(
        {"sub": str(user_id), "exp": datetime.now(UTC) + timedelta(hours=1)},
        "otra-clave-de-al-menos-32-caracteres!!",
        algorithm=JWT_ALGORITHM,
    )
    assert decode_token(forged) is None


def test_token_expires_in_8_hours() -> None:
    token = create_access_token(uuid.uuid4())
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
    assert payload["exp"] - payload["iat"] == 8 * 60 * 60


# POST /auth/login


def test_login_ok_sets_httponly_cookie(client: TestClient, world: World) -> None:
    response = _login(client, world.admin.email)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == world.admin.email
    assert body["role"] == "admin"
    assert body["locale"] == "es-AR"
    assert body["units"] == []

    set_cookie = response.headers["set-cookie"]
    assert set_cookie.startswith(f"{SESSION_COOKIE_NAME}=")
    assert "HttpOnly" in set_cookie
    assert "samesite=lax" in set_cookie.lower()
    assert "Path=/" in set_cookie
    assert "Max-Age=28800" in set_cookie
    assert "access_token" not in body  # el token viaja solo en la cookie


def test_login_normalizes_email_and_updates_last_login(
    client: TestClient, world: World, db_session: Session
) -> None:
    assert world.admin.last_login_at is None
    response = _login(client, f"  {world.admin.email.upper()} ")
    assert response.status_code == 200
    db_session.refresh(world.admin)
    assert world.admin.last_login_at is not None


@pytest.mark.parametrize("case", ["wrong_password", "unknown_email", "inactive_user"])
def test_login_fails_with_same_generic_401(client: TestClient, world: World, case: str) -> None:
    email, password = {
        "wrong_password": (world.admin.email, "incorrecta"),
        "unknown_email": ("nadie@ediflow.test", PASSWORD),
        "inactive_user": (world.inactive.email, PASSWORD),
    }[case]
    response = _login(client, email, password)
    assert response.status_code == 401
    assert response.json() == {
        "detail": "Email o contraseña incorrectos.",
        "code": "INVALID_CREDENTIALS",
    }
    assert "set-cookie" not in response.headers


def test_login_ip_rate_limit_with_many_emails(client: TestClient, world: World) -> None:
    # Freno general por IP (20 por minuto): probar muchos emails distintos también frena.
    for i in range(settings.LOGIN_IP_RATE_LIMIT_PER_MINUTE):
        assert _login(client, f"nadie-{i}@ediflow.test", "incorrecta").status_code == 401
    response = _login(client, world.admin.email)
    assert response.status_code == 429
    assert response.json()["code"] == "TOO_MANY_REQUESTS"
    assert int(response.headers["retry-after"]) > 0


# GET /auth/me


def test_me_without_cookie_returns_401(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json() == {"detail": "No autenticado.", "code": "UNAUTHORIZED"}


def test_me_with_invalid_or_expired_token_returns_401(client: TestClient, world: World) -> None:
    client.cookies.set(SESSION_COOKIE_NAME, "token-invalido")
    assert client.get("/api/v1/auth/me").status_code == 401

    expired = jwt.encode(
        {"sub": str(world.admin.id), "exp": datetime.now(UTC) - timedelta(minutes=1)},
        settings.SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    client.cookies.set(SESSION_COOKIE_NAME, expired)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_returns_resident_with_building_and_units(client: TestClient, world: World) -> None:
    assert _login(client, world.resident.email).status_code == 200
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(world.resident.id)
    assert body["role"] == "resident"
    assert body["locale"] == "es-AR"
    assert body["building"] == {
        "id": str(world.building.id),
        "name": "Torre A",
        "country_code": "AR",
        "locale": "es-AR",
        "timezone": "America/Argentina/Buenos_Aires",
    }
    assert body["units"] == [{"id": str(world.unit.id), "code": "4B", "floor": "4"}]


def test_user_deactivated_after_login_gets_401(
    client: TestClient, world: World, db_session: Session
) -> None:
    assert _login(client, world.reception.email).status_code == 200
    world.reception.status = "inactive"
    db_session.commit()
    assert client.get("/api/v1/auth/me").status_code == 401


# POST /auth/logout


def test_logout_clears_cookie(client: TestClient, world: World) -> None:
    assert _login(client, world.admin.email).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200

    response = client.post("/api/v1/auth/logout", headers=CSRF)
    assert response.status_code == 204
    assert 'session=""' in response.headers["set-cookie"]
    assert client.get("/api/v1/auth/me").status_code == 401


# CSRF


def test_post_without_csrf_header_is_rejected(client: TestClient, world: World) -> None:
    response = client.post(
        "/api/v1/auth/login", json={"email": world.admin.email, "password": PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["code"] == "CSRF_HEADER_MISSING"

    wrong = client.post("/api/v1/auth/logout", headers={"X-Requested-With": "XMLHttpRequest"})
    assert wrong.status_code == 403


def test_get_does_not_require_csrf_header(client: TestClient) -> None:
    assert client.get("/api/v1/health").status_code == 200


# require_role, get_current_building y get_resident_unit_ids


@pytest.fixture()
def perms_client(db_session: Session) -> TestClient:
    """App mínima con endpoints de prueba que usan las dependencias de permisos."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/solo-admin")
    def solo_admin(user: Annotated[User, Depends(require_role("admin"))]) -> dict[str, str]:
        return {"role": user.role}

    @app.get("/staff")
    def staff(
        user: Annotated[User, Depends(require_role("admin", "reception"))],
    ) -> dict[str, str]:
        return {"role": user.role}

    @app.get("/contexto")
    def contexto(
        building_id: Annotated[uuid.UUID, Depends(get_current_building)],
        unit_ids: Annotated[list[uuid.UUID], Depends(get_resident_unit_ids)],
    ) -> dict[str, object]:
        return {"building_id": str(building_id), "unit_ids": [str(u) for u in unit_ids]}

    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def _as(client: TestClient, user: User) -> TestClient:
    client.cookies.set(SESSION_COOKIE_NAME, create_access_token(user.id))
    return client


def test_require_role_allows_and_forbids(perms_client: TestClient, world: World) -> None:
    assert _as(perms_client, world.admin).get("/solo-admin").json() == {"role": "admin"}

    response = _as(perms_client, world.reception).get("/solo-admin")
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN_ROLE"

    assert _as(perms_client, world.reception).get("/staff").status_code == 200
    assert _as(perms_client, world.resident).get("/staff").status_code == 403


def test_require_role_without_session_returns_401(perms_client: TestClient) -> None:
    assert perms_client.get("/solo-admin").status_code == 401


def test_current_building_and_resident_units(perms_client: TestClient, world: World) -> None:
    resident_ctx = _as(perms_client, world.resident).get("/contexto").json()
    assert resident_ctx == {
        "building_id": str(world.building.id),
        "unit_ids": [str(world.unit.id)],
    }

    admin_ctx = _as(perms_client, world.admin).get("/contexto").json()
    assert admin_ctx == {"building_id": str(world.building.id), "unit_ids": []}


def test_get_current_user_rejects_token_of_deleted_user(perms_client: TestClient) -> None:
    perms_client.cookies.set(SESSION_COOKIE_NAME, create_access_token(uuid.uuid4()))
    assert perms_client.get("/staff").status_code == 401


def test_login_sets_secure_cookie_in_production(
    client: TestClient, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "ENV", "production")
    response = _login(client, world.admin.email)
    assert response.status_code == 200
    assert "Secure" in response.headers["set-cookie"]


def test_inactive_building_blocks_login_and_me(
    client: TestClient, world: World, db_session: Session
) -> None:
    assert _login(client, world.admin.email).status_code == 200
    world.building.status = "inactive"
    db_session.commit()

    assert client.get("/api/v1/auth/me").status_code == 401
    response = _login(client, world.admin.email)
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


def test_inactive_unit_and_membership_excluded_from_me_and_deps(
    client: TestClient, perms_client: TestClient, world: World, db_session: Session
) -> None:
    inactive_unit = Unit(building_id=world.building.id, code="9Z", floor="9", status="inactive")
    former_unit = Unit(building_id=world.building.id, code="8Y", floor="8", status="active")
    db_session.add_all([inactive_unit, former_unit])
    db_session.flush()
    db_session.add_all(
        [
            UnitResident(
                building_id=world.building.id,
                unit_id=inactive_unit.id,
                user_id=world.resident.id,
                relation_type="owner",
                status="active",
            ),
            UnitResident(
                building_id=world.building.id,
                unit_id=former_unit.id,
                user_id=world.resident.id,
                relation_type="tenant",
                status="inactive",
            ),
        ]
    )
    db_session.commit()

    assert _login(client, world.resident.email).status_code == 200
    me_body = client.get("/api/v1/auth/me").json()
    assert me_body["units"] == [{"id": str(world.unit.id), "code": "4B", "floor": "4"}]

    ctx = _as(perms_client, world.resident).get("/contexto").json()
    assert ctx["unit_ids"] == [str(world.unit.id)]


def test_rate_limiter_prunes_expired_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [100.0]
    monkeypatch.setattr("app.core.rate_limit.time.monotonic", lambda: clock[0])

    limiter = RateLimiter(max_attempts=2, window_seconds=10)
    assert limiter.hit("ip-1") is None
    assert "ip-1" in limiter._attempts

    clock[0] = 111.0
    limiter._prune_expired(clock[0])
    assert "ip-1" not in limiter._attempts

    # También limpia una clave individual al recibir un nuevo intento tras vencer la ventana.
    assert limiter.hit("ip-2") is None
    clock[0] = 122.0
    assert limiter.hit("ip-2") is None
    assert len(limiter._attempts["ip-2"]) == 1
