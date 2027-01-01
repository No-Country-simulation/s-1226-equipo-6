"""Tests de BE-05: panel SQLAdmin en /admin (login, altas, hash oculto y sin borrado)."""

import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.admin.auth import ADMIN_SESSION_COOKIE
from app.auth.models import LoginAttempt
from app.buildings.models import Building, Unit, UnitResident
from app.core.config import Settings, settings
from app.core.security import SESSION_COOKIE_NAME, hash_password, verify_password
from app.main import admin
from app.organizations.models import Organization
from app.users.models import User

PASSWORD = "Clave-Admin-123"  # gitleaks:allow (contraseña de prueba)
NEW_PASSWORD = "Clave-Nueva-456"  # gitleaks:allow (contraseña de prueba)


@pytest.fixture()
def panel(client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cliente del panel: SQLAdmin y su login usan la misma transacción del test."""
    maker = sessionmaker(
        bind=db_session.connection(),
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    for view in admin._views:
        monkeypatch.setattr(view, "session_maker", maker)
    monkeypatch.setattr(admin.authentication_backend, "session_factory", maker)
    return client


@pytest.fixture()
def org(db_session: Session) -> Organization:
    organization = Organization(name="Org Test")
    db_session.add(organization)
    db_session.flush()
    return organization


@pytest.fixture()
def building(db_session: Session, org: Organization) -> Building:
    b = Building(
        organization_id=org.id,
        name="Torre Test",
        address_line="Calle 1",
        city="CABA",
        country_code="AR",
        locale="",
        timezone="",
    )
    db_session.add(b)
    db_session.flush()
    return b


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
def admin_user(db_session: Session, building: Building) -> User:
    return _user(db_session, building, "admin")


def _login(panel: TestClient, email: str, password: str = PASSWORD) -> httpx.Response:
    return panel.post(
        "/admin/login",
        data={"username": email, "password": password},
        follow_redirects=False,
    )


@pytest.fixture()
def logged(panel: TestClient, admin_user: User) -> TestClient:
    response = _login(panel, admin_user.email)
    assert response.status_code == 302
    return panel


def _create(panel: TestClient, view: str, data: dict[str, str]) -> httpx.Response:
    return panel.post(
        f"/admin/{view}/create", data={**data, "save": "Save"}, follow_redirects=False
    )


# --- Login ----------------------------------------------------------------------------


def test_panel_redirects_to_login_without_session(panel: TestClient) -> None:
    response = panel.get("/admin/", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"].endswith("/admin/login")


def test_admin_can_log_in(panel: TestClient, admin_user: User) -> None:
    response = _login(panel, admin_user.email.upper())
    assert response.status_code == 302
    assert panel.get("/admin/", follow_redirects=False).status_code == 200


@pytest.mark.parametrize("role", ["reception", "resident"])
def test_non_admin_roles_cannot_log_in(
    panel: TestClient, db_session: Session, building: Building, role: str
) -> None:
    user = _user(db_session, building, role)
    assert _login(panel, user.email).status_code == 400
    assert panel.get("/admin/", follow_redirects=False).status_code == 302


def test_wrong_password_and_inactive_admin_cannot_log_in(
    panel: TestClient, db_session: Session, building: Building, admin_user: User
) -> None:
    assert _login(panel, admin_user.email, "incorrecta").status_code == 400
    admin_user.status = "inactive"
    db_session.flush()
    assert _login(panel, admin_user.email).status_code == 400


def test_failed_panel_logins_count_for_lockout(
    panel: TestClient, db_session: Session, admin_user: User
) -> None:
    for _ in range(settings.LOGIN_MAX_FAILED_ATTEMPTS):
        assert _login(panel, admin_user.email, "incorrecta").status_code == 400
    attempts = db_session.scalars(
        select(LoginAttempt).where(LoginAttempt.email == admin_user.email)
    ).all()
    assert len(attempts) == settings.LOGIN_MAX_FAILED_ATTEMPTS
    # Bloqueado: ni con la contraseña correcta entra.
    assert _login(panel, admin_user.email).status_code == 400


def test_archived_admin_loses_session(
    logged: TestClient, db_session: Session, admin_user: User
) -> None:
    admin_user.status = "inactive"
    db_session.flush()
    assert logged.get("/admin/", follow_redirects=False).status_code == 302


def test_logout_closes_panel_session(logged: TestClient) -> None:
    logged.get("/admin/logout", follow_redirects=False)
    assert logged.get("/admin/", follow_redirects=False).status_code == 302


def test_panel_cookie_is_separate_from_api_cookie(panel: TestClient, admin_user: User) -> None:
    response = _login(panel, admin_user.email)
    set_cookie = response.headers["set-cookie"]
    assert set_cookie.startswith(f"{ADMIN_SESSION_COOKIE}=")
    assert "path=/admin" in set_cookie.lower()
    assert "samesite=strict" in set_cookie.lower()
    assert "httponly" in set_cookie.lower()
    assert SESSION_COOKIE_NAME not in panel.cookies


def test_superuser_from_env_can_log_in(panel: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "ADMIN_SUPERUSER_EMAIL", "root@ediflow.test")
    monkeypatch.setattr(settings, "ADMIN_SUPERUSER_PASSWORD", PASSWORD)
    assert _login(panel, "root@ediflow.test", "otra").status_code == 400
    assert _login(panel, "ROOT@ediflow.test").status_code == 302
    assert panel.get("/admin/", follow_redirects=False).status_code == 200
    # Si se saca del .env, la sesión deja de valer.
    monkeypatch.setattr(settings, "ADMIN_SUPERUSER_EMAIL", "")
    monkeypatch.setattr(settings, "ADMIN_SUPERUSER_PASSWORD", "")
    assert panel.get("/admin/", follow_redirects=False).status_code == 302


def test_superuser_disabled_by_default(panel: TestClient) -> None:
    assert settings.admin_superuser_email is None
    assert _login(panel, "", "").status_code == 400


def test_superuser_settings_validation() -> None:
    with pytest.raises(ValueError, match="van juntos"):
        Settings(ADMIN_SUPERUSER_EMAIL="root@ediflow.test", ADMIN_SUPERUSER_PASSWORD="")
    with pytest.raises(ValueError, match="16 caracteres"):
        Settings(
            ENV="production",
            SECRET_KEY="x" * 40,
            ADMIN_SUPERUSER_EMAIL="root@ediflow.test",
            ADMIN_SUPERUSER_PASSWORD="corta",
        )


# --- Altas ----------------------------------------------------------------------------


def test_create_building_unit_and_resident(
    logged: TestClient, db_session: Session, org: Organization
) -> None:
    response = _create(
        logged,
        "building",
        {
            "organization": str(org.id),
            "name": "Torre Lima",
            "address_line": "Av. Larco 100",
            "city": "Lima",
            "country_code": "PE",
            "status": "active",
        },
    )
    assert response.status_code == 302, response.text
    new_building = db_session.scalars(select(Building).where(Building.name == "Torre Lima")).one()
    assert new_building.locale == "es-PE"
    assert new_building.timezone == "America/Lima"

    response = _create(
        logged,
        "unit",
        {
            "building": str(new_building.id),
            "code": "1A",
            "floor": "1",
            "unit_type": "apartment",
            "status": "active",
        },
    )
    assert response.status_code == 302, response.text
    unit = db_session.scalars(select(Unit).where(Unit.building_id == new_building.id)).one()

    response = _create(
        logged,
        "user",
        {
            "building": str(new_building.id),
            "full_name": "Ana Pérez",
            "email": "  Ana@Lima.Test ",
            "role": "resident",
            "phone": "+51987654321",
            "id_document_type": "DNI",
            "id_document_number": "12345678",
            "status": "active",
            "password": NEW_PASSWORD,
        },
    )
    assert response.status_code == 302, response.text
    resident = db_session.scalars(select(User).where(User.email == "ana@lima.test")).one()
    assert resident.password_hash.startswith("$argon2")
    assert verify_password(NEW_PASSWORD, resident.password_hash)

    response = _create(
        logged,
        "unit-resident",
        {
            "unit": str(unit.id),
            "user": str(resident.id),
            "relation_type": "owner",
            "is_primary_contact": "y",
            "status": "active",
        },
    )
    assert response.status_code == 302, response.text
    link = db_session.scalars(select(UnitResident).where(UnitResident.user_id == resident.id)).one()
    assert link.building_id == new_building.id
    assert link.unit_id == unit.id


def test_user_requires_password_on_create(logged: TestClient, building: Building) -> None:
    response = _create(
        logged,
        "user",
        {
            "building": str(building.id),
            "full_name": "Sin Clave",
            "email": "x@ediflow.test",
            "role": "resident",
            "status": "active",
            "password": "",
        },
    )
    assert response.status_code == 400
    assert "La contraseña es obligatoria" in response.text


def test_edit_user_without_password_keeps_hash(
    logged: TestClient, db_session: Session, building: Building
) -> None:
    user = _user(db_session, building, "resident")
    old_hash = user.password_hash
    data = {
        "building": str(building.id),
        "full_name": "Nombre Nuevo",
        "email": user.email,
        "role": "resident",
        "status": "active",
        "password": "",
        "save": "Save",
    }
    response = logged.post(f"/admin/user/edit/{user.id}", data=data, follow_redirects=False)
    assert response.status_code == 302, response.text
    db_session.refresh(user)
    assert user.full_name == "Nombre Nuevo"
    assert user.password_hash == old_hash

    data["password"] = NEW_PASSWORD
    logged.post(f"/admin/user/edit/{user.id}", data=data, follow_redirects=False)
    db_session.refresh(user)
    assert verify_password(NEW_PASSWORD, user.password_hash)


def test_duplicate_email_shows_friendly_error(
    logged: TestClient, building: Building, admin_user: User
) -> None:
    response = _create(
        logged,
        "user",
        {
            "building": str(building.id),
            "full_name": "Repetido",
            "email": admin_user.email,
            "role": "resident",
            "status": "active",
            "password": NEW_PASSWORD,
        },
    )
    assert response.status_code == 400
    assert "Ya existe un usuario con ese email." in response.text


def test_second_active_admin_in_building_is_rejected(
    logged: TestClient, building: Building
) -> None:
    response = _create(
        logged,
        "user",
        {
            "building": str(building.id),
            "full_name": "Otro Admin",
            "email": "otro@ediflow.test",
            "role": "admin",
            "status": "active",
            "password": NEW_PASSWORD,
        },
    )
    assert response.status_code == 400
    assert "ya tiene un admin activo" in response.text


def test_document_type_and_number_go_together(logged: TestClient, building: Building) -> None:
    response = _create(
        logged,
        "user",
        {
            "building": str(building.id),
            "full_name": "Doc",
            "email": "doc@ediflow.test",
            "role": "resident",
            "status": "active",
            "password": NEW_PASSWORD,
            "id_document_type": "DNI",
            "id_document_number": "",
        },
    )
    assert response.status_code == 400
    assert "tipo y número de documento" in response.text


def test_resident_link_requires_same_building(
    logged: TestClient, db_session: Session, org: Organization, building: Building
) -> None:
    other = Building(
        organization_id=org.id,
        name="Otra",
        address_line="x",
        city="x",
        country_code="AR",
        locale="",
        timezone="",
    )
    db_session.add(other)
    db_session.flush()
    unit = Unit(building_id=other.id, code="9Z")
    db_session.add(unit)
    db_session.flush()
    resident = _user(db_session, building, "resident")
    response = _create(
        logged,
        "unit-resident",
        {
            "unit": str(unit.id),
            "user": str(resident.id),
            "relation_type": "owner",
            "status": "active",
        },
    )
    assert response.status_code == 400
    assert "mismo edificio" in response.text


# --- Hash oculto, sin borrado y sin export ---------------------------------------------


def test_password_hash_never_shown(
    logged: TestClient, db_session: Session, building: Building, admin_user: User
) -> None:
    pages = [
        "/admin/user/list",
        f"/admin/user/details/{admin_user.id}",
        f"/admin/user/edit/{admin_user.id}",
        "/admin/user/create",
    ]
    for page in pages:
        html = logged.get(page).text
        assert "argon2" not in html, page
        assert "password_hash" not in html, page
        assert admin_user.password_hash not in html, page


def test_delete_is_disabled(logged: TestClient, db_session: Session, admin_user: User) -> None:
    response = logged.delete(f"/admin/user/delete?pks={admin_user.id}")
    assert response.status_code == 403
    assert db_session.get(User, admin_user.id) is not None


def test_export_is_disabled(logged: TestClient) -> None:
    assert logged.get("/admin/user/export/csv").status_code == 403
