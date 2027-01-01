"""Seed idempotente de datos base de demostración con Faker (`python -m app.seed`).

Crea 1 organización, 1 edificio ("Torre Palermo"), 40 unidades (10 pisos × A-D),
1 administrador, 2 recepcionistas y 60 residentes vinculados vía `unit_residents`.
Además carga 12 paquetes demo (`seed_packages`, BE-08). Las demás funciones de módulos
(`seed_visits`, `seed_reservations`, `seed_requests`) quedan vacías para `BE-06b`.
"""

import argparse
import sys
from dataclasses import dataclass

from faker import Faker
from fastapi import BackgroundTasks
from pwdlib import PasswordHash
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.buildings.models import Building, Unit, UnitResident
from app.core.config import DEFAULT_SEED_PASSWORD, settings
from app.core.db import SessionLocal
from app.organizations.models import Organization
from app.packages import service as package_service
from app.packages.models import Package
from app.packages.schemas import PackageCreate
from app.shared import registry  # noqa: F401
from app.shared.models import Base
from app.users.models import User

_password_hasher = PasswordHash.recommended()

ORGANIZATION_NAME = "Administradora EdiFlow Demo"
BUILDING_NAME = "Torre Palermo"
FLOORS = range(1, 11)
UNIT_LETTERS = ("A", "B", "C", "D")
TOTAL_RESIDENTS = 60
FAKER_SEED = 2026

DEMO_ADMIN_EMAIL = "admin@ediflow.dev"
DEMO_RECEPTION_EMAIL = "recepcion@ediflow.dev"
DEMO_RECEPTION_2_EMAIL = "recepcion2@ediflow.dev"
DEMO_RESIDENT_EMAIL = "residente@ediflow.dev"


@dataclass(frozen=True)
class LocaleProfile:
    """Parámetros regionales por locale para soportar demos multi-país."""

    faker_locale: str
    bcp47_locale: str
    country_code: str
    timezone: str
    city: str
    address_line: str
    phone_prefix: str
    document_type: str


LOCALE_PROFILES: dict[str, LocaleProfile] = {
    "es_AR": LocaleProfile(
        faker_locale="es_AR",
        bcp47_locale="es-AR",
        country_code="AR",
        timezone="America/Argentina/Buenos_Aires",
        city="Buenos Aires",
        address_line="Av. Santa Fe 3450",
        phone_prefix="+5491155",
        document_type="DNI",
    ),
    "es_PE": LocaleProfile(
        faker_locale="es_ES",
        bcp47_locale="es-PE",
        country_code="PE",
        timezone="America/Lima",
        city="Lima",
        address_line="Av. Pardo y Aliaga 640",
        phone_prefix="+5199955",
        document_type="DNI",
    ),
}


@dataclass(frozen=True)
class SeedSummary:
    """Conteo final de entidades presentes tras ejecutar el seed."""

    organizations: int
    buildings: int
    units: int
    admins: int
    receptionists: int
    residents: int
    unit_residents: int


def _resolve_locale(locale: str) -> LocaleProfile:
    normalized = locale.replace("-", "_")
    if normalized not in LOCALE_PROFILES:
        supported = ", ".join(sorted(LOCALE_PROFILES))
        raise ValueError(f"Locale no soportado: {locale!r}. Soportados: {supported}.")
    return LOCALE_PROFILES[normalized]


def _validate_password(raw_password: str, *, env: str) -> str:
    if not raw_password or not raw_password.strip() or len(raw_password) < 8:
        raise ValueError(
            "La contraseña del seed debe tener al menos 8 caracteres y no puede estar vacía."
        )
    if env == "production" and (raw_password == DEFAULT_SEED_PASSWORD or len(raw_password) < 16):
        raise RuntimeError(
            "En producción (ENV='production'), SEED_DEFAULT_PASSWORD debe configurarse con un "
            "valor distinto al predeterminado y de al menos 16 caracteres."
        )
    return raw_password


@dataclass(frozen=True)
class _UserSpec:
    email: str
    full_name: str
    phone: str
    document_type: str
    document_number: str
    role: str
    unique_hash: bool = False


@dataclass(frozen=True)
class _UnitResidentSpec:
    unit: Unit
    user_email: str
    relation_type: str
    is_primary_contact: bool


def _get_or_create_organization(db: Session) -> Organization:
    org = db.scalar(select(Organization).where(Organization.name == ORGANIZATION_NAME))
    if org is not None:
        return org
    org = Organization(name=ORGANIZATION_NAME, status="active")
    db.add(org)
    db.flush()
    return org


def _get_or_create_building(
    db: Session,
    org: Organization,
    profile: LocaleProfile,
) -> Building:
    building = db.scalar(
        select(Building).where(
            Building.organization_id == org.id,
            Building.name == BUILDING_NAME,
        )
    )
    if building is not None:
        return building
    building = Building(
        organization_id=org.id,
        name=BUILDING_NAME,
        address_line=profile.address_line,
        city=profile.city,
        country_code=profile.country_code,
        locale=profile.bcp47_locale,
        timezone=profile.timezone,
        settings={
            "visitor_data_retention_days": 180,
            "visit_approval_timeout_minutes": 30,
        },
        status="active",
    )
    db.add(building)
    db.flush()
    return building


def _get_or_create_units(db: Session, building: Building) -> list[Unit]:
    existing_by_code = {
        unit.code: unit
        for unit in db.scalars(select(Unit).where(Unit.building_id == building.id)).all()
    }
    units: list[Unit] = []
    for floor in FLOORS:
        for letter in UNIT_LETTERS:
            code = f"{floor}{letter}"
            unit = existing_by_code.get(code)
            if unit is None:
                unit = Unit(
                    building_id=building.id,
                    code=code,
                    floor=str(floor),
                    unit_type="apartment",
                    status="active",
                )
                db.add(unit)
            units.append(unit)
    db.flush()
    return units


def _get_or_create_users(
    db: Session,
    *,
    building: Building,
    specs: list[_UserSpec],
    raw_password: str,
) -> dict[str, User]:
    normalized_emails = [spec.email.lower() for spec in specs]
    existing_by_email = {
        user.email: user
        for user in db.scalars(select(User).where(User.email.in_(normalized_emails))).all()
    }

    for existing_user in existing_by_email.values():
        if existing_user.building_id != building.id:
            raise ValueError(
                f"El usuario {existing_user.email!r} ya pertenece a otro edificio "
                f"(building_id={existing_user.building_id})."
            )

    users_by_email: dict[str, User] = {}
    bulk_password_hash: str | None = None
    has_new_users = False

    for spec in specs:
        normalized_email = spec.email.lower()
        existing = existing_by_email.get(normalized_email)
        if existing is not None:
            users_by_email[normalized_email] = existing
            continue

        if spec.unique_hash:
            password_hash = _password_hasher.hash(raw_password)
        else:
            if bulk_password_hash is None:
                bulk_password_hash = _password_hasher.hash(raw_password)
            password_hash = bulk_password_hash

        user = User(
            building_id=building.id,
            email=normalized_email,
            password_hash=password_hash,
            full_name=spec.full_name,
            phone=spec.phone,
            id_document_type=spec.document_type,
            id_document_number=spec.document_number,
            role=spec.role,
            status="active",
        )
        db.add(user)
        existing_by_email[normalized_email] = user
        users_by_email[normalized_email] = user
        has_new_users = True

    if has_new_users:
        db.flush()
    return users_by_email


def _get_or_create_unit_residents(
    db: Session,
    *,
    building: Building,
    specs: list[_UnitResidentSpec],
    users_by_email: dict[str, User],
) -> None:
    existing_keys = {
        (unit_id, user_id)
        for unit_id, user_id in db.execute(
            select(UnitResident.unit_id, UnitResident.user_id).where(
                UnitResident.building_id == building.id,
                UnitResident.status == "active",
            )
        ).all()
    }

    has_new_links = False
    for spec in specs:
        user = users_by_email[spec.user_email.lower()]
        key = (spec.unit.id, user.id)
        if key in existing_keys:
            continue
        db.add(
            UnitResident(
                building_id=building.id,
                unit_id=spec.unit.id,
                user_id=user.id,
                relation_type=spec.relation_type,
                is_primary_contact=spec.is_primary_contact,
                status="active",
            )
        )
        existing_keys.add(key)
        has_new_links = True

    if has_new_links:
        db.flush()


PACKAGES_PER_BUILDING = 12
CARRIERS_BY_COUNTRY: dict[str, tuple[str, ...]] = {
    "AR": ("Correo Argentino", "Andreani", "OCA", "Mercado Libre"),
    "PE": ("Serpost", "Olva Courier", "Shalom", "Mercado Libre"),
}
PACKAGE_DESCRIPTIONS = ("Caja chica", "Caja mediana", "Sobre", "Bolsa", "Caja grande")


def seed_packages(db: Session, building: Building) -> None:
    """Carga paquetes demo (BE-08) usando el service, así quedan el log y los avisos.

    Idempotente: si el edificio ya tiene paquetes, no hace nada.
    Deja 2 de cada 3 paquetes en `notified` y 1 de cada 3 `delivered`.
    El residente demo siempre tiene un paquete pendiente de retirar.
    """
    already_seeded = db.scalar(
        select(func.count()).select_from(Package).where(Package.building_id == building.id)
    )
    if already_seeded:
        return

    reception = db.scalar(
        select(User)
        .where(User.building_id == building.id, User.role == "reception", User.status == "active")
        .order_by(User.email)
    )
    if reception is None:
        return

    demo_unit_id = db.scalar(
        select(UnitResident.unit_id)
        .join(User, User.id == UnitResident.user_id)
        .where(User.email == DEMO_RESIDENT_EMAIL, UnitResident.building_id == building.id)
    )
    units = list(
        db.scalars(
            select(Unit)
            .where(Unit.building_id == building.id, Unit.status == "active")
            .order_by(Unit.code)
        ).all()
    )
    units.sort(key=lambda unit: unit.id != demo_unit_id)  # la del residente demo primero
    carriers = CARRIERS_BY_COUNTRY.get(building.country_code, CARRIERS_BY_COUNTRY["AR"])
    background_tasks = BackgroundTasks()

    for index, unit in enumerate(units[:PACKAGES_PER_BUILDING]):
        package = package_service.register_package(
            db,
            background_tasks,
            actor=reception,
            building_id=building.id,
            data=PackageCreate(
                unit_id=unit.id,
                carrier=carriers[index % len(carriers)],
                tracking_code=f"DEMO-{index + 1:04d}",
                description=PACKAGE_DESCRIPTIONS[index % len(PACKAGE_DESCRIPTIONS)],
            ),
        )
        if index % 3 == 2:
            package_service.deliver_package(
                db,
                background_tasks,
                actor=reception,
                building_id=building.id,
                package_id=package.id,
                picked_up_by="Titular de la unidad",
            )


def seed_visits(db: Session, building: Building) -> None:
    """Completa datos demo de visitas y pases QR. Implementado en BE-06b."""
    pass


def seed_reservations(db: Session, building: Building) -> None:
    """Completa datos demo de espacios comunes y reservas. Implementado en BE-06b."""
    pass


def seed_requests(db: Session, building: Building) -> None:
    """Completa datos demo de incidentes y mantenimiento. Implementado en BE-06b."""
    pass


def reset_database(db: Session, *, env: str) -> None:
    """Borra datos de todas las tablas registradas para recrear el seed en desarrollo.

    Solo permitido cuando `ENV == 'development'` (nunca en test ni producción).
    """
    if env != "development":
        raise RuntimeError(
            f"El flag --reset solo está permitido cuando ENV='development' (actual: {env!r})."
        )
    db.expunge_all()
    bind = db.get_bind()
    existing_tables = set(inspect(bind).get_table_names())
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in existing_tables:
            db.execute(table.delete())
    db.flush()


def seed_database(
    db: Session,
    *,
    locale: str = "es_AR",
    reset: bool = False,
    env: str | None = None,
    default_password: str | None = None,
) -> SeedSummary:
    """Puebla la base con los datos demo base de forma idempotente."""
    active_env = settings.ENV if env is None else env
    profile = _resolve_locale(locale)
    raw_password = _validate_password(
        settings.SEED_DEFAULT_PASSWORD if default_password is None else default_password,
        env=active_env,
    )
    if reset:
        reset_database(db, env=active_env)

    faker = Faker(profile.faker_locale)
    faker.seed_instance(FAKER_SEED)

    org = _get_or_create_organization(db)
    building = _get_or_create_building(db, org, profile)
    units = _get_or_create_units(db, building)

    user_specs: list[_UserSpec] = [
        # 1 admin fijo
        _UserSpec(
            email=DEMO_ADMIN_EMAIL,
            full_name="Administrador Torre Palermo",
            phone=f"{profile.phone_prefix}00001",
            document_type=profile.document_type,
            document_number="30100001",
            role="admin",
            unique_hash=True,
        ),
        # 2 recepcionistas (1 fija + 1 generada con Faker)
        _UserSpec(
            email=DEMO_RECEPTION_EMAIL,
            full_name="Recepción Turno Mañana",
            phone=f"{profile.phone_prefix}00002",
            document_type=profile.document_type,
            document_number="32100002",
            role="reception",
            unique_hash=True,
        ),
        _UserSpec(
            email=DEMO_RECEPTION_2_EMAIL,
            full_name=faker.name(),
            phone=f"{profile.phone_prefix}00003",
            document_type=profile.document_type,
            document_number="32100003",
            role="reception",
        ),
        # 60 residentes: 1 fijo en unidad 1A + 59 con Faker distribuidos en las 40 unidades
        _UserSpec(
            email=DEMO_RESIDENT_EMAIL,
            full_name="Residente Demo 1A",
            phone=f"{profile.phone_prefix}00004",
            document_type=profile.document_type,
            document_number="35100004",
            role="resident",
            unique_hash=True,
        ),
    ]
    link_specs: list[_UnitResidentSpec] = [
        _UnitResidentSpec(
            unit=units[0],
            user_email=DEMO_RESIDENT_EMAIL,
            relation_type="owner",
            is_primary_contact=True,
        ),
    ]

    for index in range(1, TOTAL_RESIDENTS):
        is_primary = index < len(units)
        unit = units[index] if is_primary else units[index - len(units)]
        if is_primary:
            relation_type = "owner" if index % 2 == 0 else "tenant"
        else:
            relation_type = "family" if index % 2 == 0 else "tenant"

        resident_email = f"residente{index:02d}@ediflow.dev"
        user_specs.append(
            _UserSpec(
                email=resident_email,
                full_name=faker.name(),
                phone=f"{profile.phone_prefix}{10000 + index:05d}",
                document_type=profile.document_type,
                document_number=f"{35000000 + index:08d}",
                role="resident",
            )
        )
        link_specs.append(
            _UnitResidentSpec(
                unit=unit,
                user_email=resident_email,
                relation_type=relation_type,
                is_primary_contact=is_primary,
            )
        )

    users_by_email = _get_or_create_users(
        db,
        building=building,
        specs=user_specs,
        raw_password=raw_password,
    )
    _get_or_create_unit_residents(
        db,
        building=building,
        specs=link_specs,
        users_by_email=users_by_email,
    )

    # Datos de módulos: paquetes (BE-08). El resto queda para BE-06b.
    seed_packages(db, building)
    seed_visits(db, building)
    seed_reservations(db, building)
    seed_requests(db, building)

    db.commit()

    role_counts: dict[str, int] = {
        role: count
        for role, count in db.execute(
            select(User.role, func.count())
            .where(User.building_id == building.id)
            .group_by(User.role)
        ).all()
    }
    return SeedSummary(
        organizations=db.scalar(select(func.count()).select_from(Organization)) or 0,
        buildings=db.scalar(select(func.count()).select_from(Building)) or 0,
        units=db.scalar(
            select(func.count()).select_from(Unit).where(Unit.building_id == building.id)
        )
        or 0,
        admins=role_counts.get("admin", 0),
        receptionists=role_counts.get("reception", 0),
        residents=role_counts.get("resident", 0),
        unit_residents=db.scalar(
            select(func.count())
            .select_from(UnitResident)
            .where(UnitResident.building_id == building.id)
        )
        or 0,
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Carga datos base de demostración en EdiFlow de forma idempotente."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Borra y recrea los datos antes de ejecutar el seed (solo si ENV=development).",
    )
    parser.add_argument(
        "--locale",
        default="es_AR",
        help="Locale regional para generar datos demo (por defecto: es_AR).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    db = SessionLocal()
    try:
        summary = seed_database(db, locale=args.locale, reset=args.reset)
    except (RuntimeError, ValueError) as exc:
        db.rollback()
        print(f"Error al ejecutar seed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(
        "Seed completado: "
        f"{summary.organizations} organización, "
        f"{summary.buildings} edificio ({BUILDING_NAME}), "
        f"{summary.units} unidades, "
        f"{summary.admins} admin, "
        f"{summary.receptionists} recepcionistas, "
        f"{summary.residents} residentes "
        f"({summary.unit_residents} vínculos en unit_residents)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
