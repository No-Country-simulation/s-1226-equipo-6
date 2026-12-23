"""Tests del core del backend: config, errores, router v1, mixins y rollback DB."""

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.core.config import Settings, settings
from app.core.errors import Conflict, Forbidden, NotFound, register_exception_handlers
from app.main import app
from app.shared.models import (
    NAMING_CONVENTION,
    Base,
    BuildingScopedMixin,
    TimestampMixin,
    UUIDPkMixin,
)


def test_settings_loads_expected_fields() -> None:
    assert settings.DATABASE_URL.startswith("postgresql+psycopg://")
    assert settings.TEST_DATABASE_URL.startswith("postgresql+psycopg://")
    assert settings.SMTP_PORT > 0
    assert settings.FRONTEND_URL.startswith("http")


def test_settings_production_requires_strong_secret_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(ValidationError):
        Settings(ENV="production", _env_file=None)

    valid_settings = Settings(ENV="production", SECRET_KEY="a" * 32, _env_file=None)
    assert valid_settings.ENV == "production"
    assert valid_settings.SECRET_KEY == "a" * 32


def test_base_naming_convention_matches_der() -> None:
    assert set(NAMING_CONVENTION.keys()) == {"ix", "uq", "ck", "fk", "pk"}
    assert Base.metadata.naming_convention == NAMING_CONVENTION
    assert hasattr(UUIDPkMixin, "id")
    assert hasattr(TimestampMixin, "created_at")
    assert hasattr(TimestampMixin, "updated_at")
    assert "building_id" in BuildingScopedMixin.__dict__


def test_api_v1_health_returns_200(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_domain_and_validation_error_handlers() -> None:
    test_app = FastAPI()
    register_exception_handlers(test_app)
    router = APIRouter(prefix="/api/v1")

    class SamplePayload(BaseModel):
        count: int

    @router.get("/not-found")
    def raise_not_found() -> None:
        raise NotFound()

    @router.get("/forbidden")
    def raise_forbidden() -> None:
        raise Forbidden()

    @router.get("/conflict")
    def raise_conflict() -> None:
        raise Conflict(
            detail="El paquete ya fue entregado.",
            code="PACKAGE_ALREADY_DELIVERED",
        )

    @router.post("/validate")
    def validate_payload(payload: SamplePayload) -> dict[str, int]:
        return {"count": payload.count}

    test_app.include_router(router)
    http = TestClient(test_app)

    res_404 = http.get("/api/v1/not-found")
    assert res_404.status_code == 404
    assert res_404.json() == {
        "detail": "El recurso solicitado no existe.",
        "code": "RESOURCE_NOT_FOUND",
    }

    res_403 = http.get("/api/v1/forbidden")
    assert res_403.status_code == 403
    assert res_403.json() == {
        "detail": "No tienes permisos para realizar esta acción.",
        "code": "FORBIDDEN_ROLE",
    }

    res_409 = http.get("/api/v1/conflict")
    assert res_409.status_code == 409
    assert res_409.json() == {
        "detail": "El paquete ya fue entregado.",
        "code": "PACKAGE_ALREADY_DELIVERED",
    }

    res_422 = http.post("/api/v1/validate", json={"count": "no-es-numero"})
    assert res_422.status_code == 422
    body_422 = res_422.json()
    assert body_422["code"] == "VALIDATION_ERROR"
    assert body_422["detail"] == "Los datos enviados no son válidos."
    assert len(body_422["errors"]) == 1
    assert body_422["errors"][0]["field"] == "count"


def test_validation_error_preserves_body_field_names() -> None:
    test_app = FastAPI()
    register_exception_handlers(test_app)
    router = APIRouter(prefix="/api/v1")

    class Comment(BaseModel):
        body: str

    class NestedMessage(BaseModel):
        body: str

    class Envelope(BaseModel):
        message: NestedMessage

    @router.post("/comments")
    def create_comment(payload: Comment) -> dict[str, str]:
        return {"body": payload.body}

    @router.post("/envelopes")
    def create_envelope(payload: Envelope) -> dict[str, str]:
        return {"body": payload.message.body}

    test_app.include_router(router)
    http = TestClient(test_app)

    res_flat = http.post("/api/v1/comments", json={})
    assert res_flat.status_code == 422
    assert res_flat.json()["errors"][0]["field"] == "body"

    res_nested = http.post("/api/v1/envelopes", json={"message": {}})
    assert res_nested.status_code == 422
    assert res_nested.json()["errors"][0]["field"] == "message.body"


def test_http_exception_handler_formats_404_and_405() -> None:
    http = TestClient(app)

    res_404 = http.get("/api/v1/does-not-exist")
    assert res_404.status_code == 404
    body_404 = res_404.json()
    assert body_404["code"] == "RESOURCE_NOT_FOUND"
    assert isinstance(body_404["detail"], str) and body_404["detail"]

    res_405 = http.post("/api/v1/health")
    assert res_405.status_code == 405
    body_405 = res_405.json()
    assert body_405["code"] == "METHOD_NOT_ALLOWED"
    assert isinstance(body_405["detail"], str) and body_405["detail"]


def test_db_session_settings_and_savepoint_rollback(
    db_session: Session,
    test_engine: Engine,
) -> None:
    current_db = db_session.execute(text("SELECT current_database()")).scalar_one()
    assert current_db == "ediflow_test"
    assert db_session.autoflush is False
    assert db_session.expire_on_commit is False

    with test_engine.begin() as ddl_conn:
        ddl_conn.execute(text("CREATE TABLE _be01_rollback_probe (id INT PRIMARY KEY)"))

    try:
        with test_engine.connect() as tx_conn:
            outer_tx = tx_conn.begin()
            probe_session = Session(
                bind=tx_conn,
                autoflush=False,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            try:
                probe_session.execute(text("INSERT INTO _be01_rollback_probe (id) VALUES (1)"))
                probe_session.commit()
                inside_count = probe_session.execute(
                    text("SELECT count(*) FROM _be01_rollback_probe")
                ).scalar_one()
                assert inside_count == 1
            finally:
                probe_session.close()
                outer_tx.rollback()

        with test_engine.connect() as verify_conn:
            persisted_count = verify_conn.execute(
                text("SELECT count(*) FROM _be01_rollback_probe")
            ).scalar_one()
            assert persisted_count == 0
    finally:
        with test_engine.begin() as cleanup_conn:
            cleanup_conn.execute(text("DROP TABLE IF EXISTS _be01_rollback_probe"))
