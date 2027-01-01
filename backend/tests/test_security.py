"""Tests de SEC-01: bloqueo de login por email + IP, CORS y cookie segura."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.models import LoginAttempt
from app.buildings.models import Building
from app.core.config import Settings, settings
from app.core.cors import setup_cors
from app.core.security import hash_password
from app.organizations.models import Organization
from app.users.models import User

PASSWORD = "Clave-Segura-123"  # gitleaks:allow (contraseña de prueba)
CSRF = {"X-Requested-With": "ediflow"}
TESTCLIENT_IP = "testclient"  # la IP que informa el TestClient de Starlette
FRONT = "http://localhost:5173"


@pytest.fixture()
def user(db_session: Session) -> User:
    org = Organization(name="Administradora Demo")
    db_session.add(org)
    db_session.flush()
    building = Building(
        organization_id=org.id,
        name="Torre A",
        address_line="Calle Falsa 123",
        city="Buenos Aires",
        country_code="AR",
    )
    db_session.add(building)
    db_session.flush()
    admin = User(
        building_id=building.id,
        email=f"admin-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash=hash_password(PASSWORD),
        full_name="Admin",
        role="admin",
    )
    db_session.add(admin)
    db_session.commit()
    return admin


def _login(client: TestClient, email: str, password: str = PASSWORD) -> httpx.Response:
    response: httpx.Response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}, headers=CSRF
    )
    return response


def _failures(db: Session, email: str) -> int:
    count = db.scalar(
        select(func.count()).select_from(LoginAttempt).where(LoginAttempt.email == email)
    )
    return int(count or 0)


# Bloqueo por email + IP


def test_sixth_failed_login_returns_429_too_many_attempts(client: TestClient, user: User) -> None:
    for _ in range(5):
        assert _login(client, user.email, "incorrecta").status_code == 401
    response = _login(client, user.email, "incorrecta")
    assert response.status_code == 429
    assert response.json()["code"] == "TOO_MANY_ATTEMPTS"
    retry_after = int(response.headers["retry-after"])
    assert 0 < retry_after <= 15 * 60


def test_locked_email_is_rejected_even_with_correct_password(
    client: TestClient, user: User
) -> None:
    for _ in range(5):
        _login(client, user.email, "incorrecta")
    response = _login(client, user.email)
    assert response.status_code == 429
    assert "set-cookie" not in response.headers


def test_lock_is_per_email(client: TestClient, user: User) -> None:
    for _ in range(5):
        _login(client, "otro@ediflow.test", "incorrecta")
    assert _login(client, "otro@ediflow.test", "incorrecta").status_code == 429
    assert _login(client, user.email).status_code == 200


def test_lock_counts_email_case_insensitive(client: TestClient, user: User) -> None:
    for i in range(5):
        email = user.email.upper() if i % 2 else f"  {user.email} "
        _login(client, email, "incorrecta")
    assert _login(client, user.email).status_code == 429


def test_successful_login_resets_failures(
    client: TestClient, user: User, db_session: Session
) -> None:
    for _ in range(4):
        _login(client, user.email, "incorrecta")
    assert _failures(db_session, user.email) == 4
    assert _login(client, user.email).status_code == 200
    assert _failures(db_session, user.email) == 0
    for _ in range(4):
        assert _login(client, user.email, "incorrecta").status_code == 401


def test_failures_older_than_window_do_not_count(
    client: TestClient, user: User, db_session: Session
) -> None:
    old = datetime.now(UTC) - timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES, seconds=1)
    db_session.add_all(
        [
            LoginAttempt(email=user.email, ip_address=TESTCLIENT_IP, attempted_at=old)
            for _ in range(5)
        ]
    )
    db_session.commit()
    assert _login(client, user.email).status_code == 200


def test_new_failure_prunes_expired_rows(
    client: TestClient, user: User, db_session: Session
) -> None:
    old = datetime.now(UTC) - timedelta(hours=1)
    db_session.add(LoginAttempt(email="viejo@ediflow.test", ip_address="1.2.3.4", attempted_at=old))
    db_session.commit()
    _login(client, user.email, "incorrecta")
    assert _failures(db_session, "viejo@ediflow.test") == 0
    assert _failures(db_session, user.email) == 1


def test_lock_limits_come_from_settings(
    client: TestClient, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "LOGIN_MAX_FAILED_ATTEMPTS", 2)
    for _ in range(2):
        assert _login(client, user.email, "incorrecta").status_code == 401
    assert _login(client, user.email, "incorrecta").status_code == 429


# CORS


@pytest.fixture()
def cors_client() -> TestClient:
    app = FastAPI()
    setup_cors(app, [FRONT])

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"ok": "si"}

    return TestClient(app)


def test_allowed_origin_gets_cors_headers(cors_client: TestClient) -> None:
    response = cors_client.get("/ping", headers={"Origin": FRONT})
    assert response.headers["access-control-allow-origin"] == FRONT
    assert response.headers["access-control-allow-credentials"] == "true"


def test_disallowed_origin_gets_no_cors_headers(cors_client: TestClient) -> None:
    response = cors_client.get("/ping", headers={"Origin": "https://otro.com"})
    assert "access-control-allow-origin" not in response.headers


def test_preflight_from_disallowed_origin_is_rejected(cors_client: TestClient) -> None:
    headers = {"Origin": "https://otro.com", "Access-Control-Request-Method": "POST"}
    response = cors_client.options("/ping", headers=headers)
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_preflight_from_allowed_origin_allows_csrf_header(cors_client: TestClient) -> None:
    headers = {
        "Origin": FRONT,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,x-requested-with",
    }
    response = cors_client.options("/ping", headers=headers)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONT


def test_without_origins_no_cors_headers() -> None:
    app = FastAPI()
    setup_cors(app, [])

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"ok": "si"}

    response = TestClient(app).get("/ping", headers={"Origin": FRONT})
    assert "access-control-allow-origin" not in response.headers


def test_cors_origins_parsed_from_env() -> None:
    config = Settings(CORS_ORIGINS=" http://localhost:5173/ , https://demo.ediflow.app ")
    assert config.cors_origins == ["http://localhost:5173", "https://demo.ediflow.app"]
    assert Settings(CORS_ORIGINS="").cors_origins == []


def test_cors_wildcard_is_rejected() -> None:
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        Settings(CORS_ORIGINS="*")
    with pytest.raises(ValueError):
        setup_cors(FastAPI(), ["*"])


# Cookie segura


@pytest.mark.parametrize(
    ("env", "override", "expected"),
    [
        ("development", None, False),
        ("test", None, False),
        ("production", None, True),
        ("development", True, True),
    ],
)
def test_session_cookie_secure_setting(env: str, override: bool | None, expected: bool) -> None:
    config = Settings(
        ENV=env,
        SECRET_KEY="x" * 40,
        SESSION_COOKIE_SECURE=override,  # type: ignore[arg-type]
    )
    assert config.session_cookie_secure is expected


def test_session_cookie_flags_in_production(
    client: TestClient, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "ENV", "production")
    set_cookie = _login(client, user.email).headers["set-cookie"]
    assert "HttpOnly" in set_cookie
    assert "Secure" in set_cookie
    assert "samesite=lax" in set_cookie.lower()
