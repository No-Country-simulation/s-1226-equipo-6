"""Tests de BE-18: catálogo de países, validadores por país y GET /api/v1/meta/country."""

import uuid
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.buildings.models import Building
from app.core.db import get_db
from app.core.deps import get_current_country_code
from app.core.errors import register_exception_handlers
from app.core.security import SESSION_COOKIE_NAME, create_access_token
from app.organizations.models import Organization
from app.shared.countries import (
    COUNTRIES,
    UnsupportedCountryError,
    country_defaults,
    is_supported_country,
)
from app.shared.validators import IdDocumentType, PhoneE164, validate_for_country
from app.users.models import User


def _org(db: Session) -> Organization:
    org = Organization(name="Administradora Demo")
    db.add(org)
    db.flush()
    return org


def _building(db: Session, country_code: str, **extra: object) -> Building:
    building = Building(
        organization_id=_org(db).id,
        name=f"Edificio {country_code}",
        address_line="Calle 123",
        city="Ciudad",
        country_code=country_code,
        **extra,
    )
    db.add(building)
    db.flush()
    return building


def _login_as(client: TestClient, db: Session, building: Building, role: str = "admin") -> User:
    user = User(
        building_id=building.id,
        email=f"{role}-{uuid.uuid4().hex[:8]}@ediflow.test",
        password_hash="x",
        full_name="Usuario Test",
        role=role,
    )
    db.add(user)
    db.commit()
    client.cookies.set(SESSION_COOKIE_NAME, create_access_token(user.id))
    return user


# Catálogo


def test_catalog_has_ar_and_pe() -> None:
    assert {"AR", "PE"} <= set(COUNTRIES)
    for config in COUNTRIES.values():
        assert config["phone_prefix"].startswith("+")
        assert config["id_document_types"]
        assert config["visitor_retention_days"] > 0


def test_country_defaults_returns_copy() -> None:
    pe = country_defaults("PE")
    assert pe["default_locale"] == "es-PE"
    assert pe["default_timezone"] == "America/Lima"
    assert pe["id_document_types"] == ["DNI", "CE", "PASSPORT"]
    pe["id_document_types"].append("OTRO")  # modificar la copia no toca el catálogo
    assert "OTRO" not in COUNTRIES["PE"]["id_document_types"]


def test_unknown_country_raises() -> None:
    assert not is_supported_country("XX")
    with pytest.raises(UnsupportedCountryError):
        country_defaults("XX")


# Valores por defecto en Building


def test_building_gets_country_defaults(db_session: Session) -> None:
    building = _building(db_session, "PE")
    assert building.locale == "es-PE"
    assert building.timezone == "America/Lima"
    assert building.settings["visitor_data_retention_days"] == 180


def test_building_keeps_explicit_values(db_session: Session) -> None:
    building = _building(
        db_session,
        "AR",
        locale="es-UY",
        timezone="America/Montevideo",
        settings={"visitor_data_retention_days": 30},
    )
    assert building.locale == "es-UY"
    assert building.timezone == "America/Montevideo"
    assert building.settings["visitor_data_retention_days"] == 30


def test_building_with_unknown_country_fails(db_session: Session) -> None:
    with pytest.raises(UnsupportedCountryError):
        _building(db_session, "XX")
    db_session.rollback()


# Validadores


class VisitorIn(BaseModel):
    full_name: str
    id_document_type: IdDocumentType
    id_document_number: str
    phone: PhoneE164 | None = None


def test_validators_without_country_check_format_only() -> None:
    visitor = VisitorIn(
        full_name="Ana", id_document_type=" ce ", id_document_number="1", phone="+51 987 654 321"
    )
    assert visitor.id_document_type == "CE"
    assert visitor.phone == "+51987654321"

    with pytest.raises(ValidationError):
        VisitorIn(full_name="Ana", id_document_type="LIBRETA", id_document_number="1")
    with pytest.raises(ValidationError):  # sin país, el teléfono tiene que traer +
        VisitorIn(full_name="Ana", id_document_type="DNI", id_document_number="1", phone="1122")


def test_validators_with_country_context() -> None:
    ok = VisitorIn.model_validate(
        {
            "full_name": "Ana",
            "id_document_type": "DNI",
            "id_document_number": "1",
            "phone": "11 2233-4455",
        },
        context={"country_code": "AR"},
    )
    assert ok.phone == "+541122334455"

    with pytest.raises(ValidationError) as exc:
        VisitorIn.model_validate(
            {"full_name": "Ana", "id_document_type": "CE", "id_document_number": "1"},
            context={"country_code": "AR"},
        )
    assert exc.value.errors()[0]["loc"] == ("id_document_type",)

    with pytest.raises(ValidationError):  # teléfono peruano en edificio argentino
        VisitorIn.model_validate(
            {
                "full_name": "Ana",
                "id_document_type": "DNI",
                "id_document_number": "1",
                "phone": "+51987654321",
            },
            context={"country_code": "AR"},
        )


@pytest.fixture()
def visitors_client(db_session: Session) -> TestClient:
    """App mínima con un endpoint que valida documento y teléfono según el país del edificio."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.post("/visitors")
    def create_visitor(
        payload: VisitorIn,
        country_code: Annotated[str, Depends(get_current_country_code)],
    ) -> VisitorIn:
        return validate_for_country(payload, country_code)

    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def test_invalid_document_for_building_country_returns_422(
    visitors_client: TestClient, db_session: Session
) -> None:
    _login_as(visitors_client, db_session, _building(db_session, "AR"))
    response = visitors_client.post(
        "/visitors",
        json={"full_name": "Ana", "id_document_type": "CE", "id_document_number": "123"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"] == [
        {
            "field": "id_document_type",
            "message": "Tipo de documento no válido para el país. Opciones: DNI, PASSPORT.",
        }
    ]


def test_valid_document_for_building_country(
    visitors_client: TestClient, db_session: Session
) -> None:
    _login_as(visitors_client, db_session, _building(db_session, "PE"))
    response = visitors_client.post(
        "/visitors",
        json={
            "full_name": "Ana",
            "id_document_type": "CE",
            "id_document_number": "123",
            "phone": "+51 987 654 321",
        },
    )
    assert response.status_code == 200
    assert response.json()["phone"] == "+51987654321"


# GET /api/v1/meta/country


def test_meta_country_requires_session(client: TestClient) -> None:
    assert client.get("/api/v1/meta/country").status_code == 401


@pytest.mark.parametrize("country_code", ["AR", "PE"])
def test_meta_country_returns_building_country(
    client: TestClient, db_session: Session, country_code: str
) -> None:
    _login_as(client, db_session, _building(db_session, country_code), role="resident")
    response = client.get("/api/v1/meta/country")
    assert response.status_code == 200
    assert response.json() == {"code": country_code, **COUNTRIES[country_code]}
