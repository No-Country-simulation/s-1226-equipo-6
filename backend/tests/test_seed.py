"""Tests de BE-06: seed base idempotente con Faker, usuarios fijos y flag --reset."""

import pytest
from pwdlib import PasswordHash
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.buildings.models import Building, Unit, UnitResident
from app.core.config import DEFAULT_SEED_PASSWORD
from app.organizations.models import Organization
from app.seed import (
    BUILDING_NAME,
    DEMO_ADMIN_EMAIL,
    DEMO_RECEPTION_EMAIL,
    DEMO_RESIDENT_EMAIL,
    seed_database,
    seed_packages,
    seed_requests,
    seed_reservations,
    seed_visits,
)
from app.users.models import User

_hasher = PasswordHash.recommended()


def test_seed_creates_expected_counts_and_demo_users(db_session: Session) -> None:
    summary = seed_database(db_session, env="development", default_password="DemoPassword123!")

    assert summary.organizations == 1
    assert summary.buildings == 1
    assert summary.units == 40
    assert summary.admins == 1
    assert summary.receptionists == 2
    assert summary.residents == 60
    assert summary.unit_residents == 60

    building = db_session.scalar(select(Building).where(Building.name == BUILDING_NAME))
    assert building is not None
    assert building.country_code == "AR"
    assert building.locale == "es-AR"
    assert building.timezone == "America/Argentina/Buenos_Aires"

    for email, expected_role in (
        (DEMO_ADMIN_EMAIL, "admin"),
        (DEMO_RECEPTION_EMAIL, "reception"),
        (DEMO_RESIDENT_EMAIL, "resident"),
    ):
        user = db_session.scalar(select(User).where(User.email == email))
        assert user is not None
        assert user.role == expected_role
        assert user.building_id == building.id
        assert _hasher.verify("DemoPassword123!", user.password_hash)

    # Verifica que las 40 unidades (1A..10D) existen y tienen contacto titular.
    unit_codes = set(db_session.scalars(select(Unit.code)).all())
    assert "1A" in unit_codes
    assert "10D" in unit_codes
    primary_count = db_session.scalar(
        select(func.count())
        .select_from(UnitResident)
        .where(UnitResident.is_primary_contact.is_(True))
    )
    assert primary_count == 40


def test_seed_is_idempotent(db_session: Session) -> None:
    first = seed_database(db_session, env="development")
    second = seed_database(db_session, env="development")

    assert second == first
    assert db_session.scalar(select(func.count()).select_from(Organization)) == 1
    assert db_session.scalar(select(func.count()).select_from(Building)) == 1
    assert db_session.scalar(select(func.count()).select_from(Unit)) == 40
    assert db_session.scalar(select(func.count()).select_from(User)) == 63
    assert db_session.scalar(select(func.count()).select_from(UnitResident)) == 60


def test_seed_reset_recreates_data_in_development(db_session: Session) -> None:
    seed_database(db_session, env="development")
    first_building = db_session.scalar(select(Building))
    assert first_building is not None
    first_building_id = first_building.id

    summary = seed_database(db_session, env="development", reset=True)
    recreated_building = db_session.scalar(select(Building))

    assert recreated_building is not None
    assert recreated_building.id != first_building_id
    assert summary.units == 40
    assert summary.residents == 60


@pytest.mark.parametrize("forbidden_env", ["production", "test"])
def test_seed_reset_rejected_outside_development(db_session: Session, forbidden_env: str) -> None:
    with pytest.raises(RuntimeError, match="ENV='development'"):
        seed_database(
            db_session,
            env=forbidden_env,
            reset=True,
            default_password="ProductionStrongPassword123!",
        )


def test_seed_supports_peru_locale(db_session: Session) -> None:
    summary = seed_database(db_session, locale="es_PE", env="development")
    building = db_session.scalar(select(Building))

    assert summary.units == 40
    assert building is not None
    assert building.country_code == "PE"
    assert building.locale == "es-PE"
    assert building.timezone == "America/Lima"


def test_seed_rejects_unsupported_locale(db_session: Session) -> None:
    with pytest.raises(ValueError, match="Locale no soportado"):
        seed_database(db_session, locale="xx_XX", env="development")


def test_seed_module_hooks_exist_and_return_none(db_session: Session) -> None:
    seed_database(db_session, env="development")
    building = db_session.scalar(select(Building))
    assert building is not None

    assert seed_packages(db_session, building) is None  # type: ignore[func-returns-value]
    assert seed_visits(db_session, building) is None  # type: ignore[func-returns-value]
    assert seed_reservations(db_session, building) is None  # type: ignore[func-returns-value]
    assert seed_requests(db_session, building) is None  # type: ignore[func-returns-value]


def test_seed_rejects_default_or_short_password_in_production(db_session: Session) -> None:
    with pytest.raises(RuntimeError, match="SEED_DEFAULT_PASSWORD"):
        seed_database(db_session, env="production", default_password=DEFAULT_SEED_PASSWORD)

    with pytest.raises(RuntimeError, match="SEED_DEFAULT_PASSWORD"):
        seed_database(db_session, env="production", default_password="ShortProd123!")


@pytest.mark.parametrize("invalid_password", ["", "   ", "1234567"])
def test_seed_rejects_empty_or_short_password(
    db_session: Session,
    invalid_password: str,
) -> None:
    with pytest.raises(ValueError, match="al menos 8 caracteres"):
        seed_database(db_session, env="development", default_password=invalid_password)


def test_seed_reset_preserves_data_when_locale_is_invalid(db_session: Session) -> None:
    seed_database(db_session, env="development")
    initial_building = db_session.scalar(select(Building))
    assert initial_building is not None
    initial_building_id = initial_building.id

    with pytest.raises(ValueError, match="Locale no soportado"):
        seed_database(db_session, locale="xx_XX", reset=True, env="development")

    preserved_building = db_session.scalar(select(Building))
    assert preserved_building is not None
    assert preserved_building.id == initial_building_id
    assert db_session.scalar(select(func.count()).select_from(Unit)) == 40
    assert db_session.scalar(select(func.count()).select_from(User)) == 63
    assert db_session.scalar(select(func.count()).select_from(UnitResident)) == 60


def test_seed_reset_clears_identity_map_and_handles_dirty_objects(db_session: Session) -> None:
    seed_database(db_session, env="development")
    first_building = db_session.scalar(select(Building))
    assert first_building is not None
    old_building_id = first_building.id

    # Modifica un objeto en memoria sin flush para verificar que reset no dispara StaleDataError.
    first_building.name = "Nombre temporal sin flush"

    seed_database(db_session, env="development", reset=True)

    assert db_session.get(Building, old_building_id) is None
    recreated_building = db_session.scalar(select(Building))
    assert recreated_building is not None
    assert recreated_building.id != old_building_id


def test_seed_rejects_seeded_email_belonging_to_another_building(db_session: Session) -> None:
    other_org = Organization(name="Otra Administradora", status="active")
    db_session.add(other_org)
    db_session.flush()

    other_building = Building(
        organization_id=other_org.id,
        name="Torre Vecina",
        address_line="Av. Corrientes 1234",
        city="Buenos Aires",
        country_code="AR",
        locale="es-AR",
        timezone="America/Argentina/Buenos_Aires",
        settings={},
        status="active",
    )
    db_session.add(other_building)
    db_session.flush()

    foreign_user = User(
        building_id=other_building.id,
        email=DEMO_RESIDENT_EMAIL,
        password_hash=_hasher.hash("OtraPassword123!"),
        full_name="Residente Otro Edificio",
        role="resident",
        status="active",
    )
    db_session.add(foreign_user)
    db_session.commit()

    with pytest.raises(ValueError, match="otro edificio"):
        seed_database(db_session, env="development")

    db_session.rollback()
    assert db_session.scalar(select(func.count()).select_from(UnitResident)) == 0
