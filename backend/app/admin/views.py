"""Vistas del panel /admin: una por modelo (BE-05).

Reglas para todas:
- No se borra nada (`can_delete = False`): se archiva pasando `status` a `inactive`.
- No se exporta (evita bajar listas con datos personales).
- Los errores de la base (email repetido, código de unidad repetido, etc.) se muestran
  como mensaje en el formulario, no como error técnico.

Para sumar un modelo (CommonSpace y otros): crear una vista que herede de `BaseAdminView`
y agregarla en `ADMIN_VIEWS`.
"""

import uuid
from typing import Any, ClassVar

from sqladmin import ModelView
from sqladmin.exceptions import ModelValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from starlette.requests import Request
from wtforms import Form, PasswordField, SelectField
from wtforms.validators import Length, Optional

from app.buildings.models import Building, Unit, UnitResident
from app.core.security import hash_password
from app.organizations.models import Organization
from app.shared.countries import COUNTRIES, UnsupportedCountryError, all_id_document_types
from app.shared.validators import normalize_phone_e164
from app.users.models import User

STATUS_CHOICES = [("active", "Activo"), ("inactive", "Inactivo (archivado)")]
ROLE_CHOICES = [("admin", "Administración"), ("reception", "Recepción"), ("resident", "Residente")]
UNIT_TYPE_CHOICES = [
    ("apartment", "Departamento"),
    ("office", "Oficina"),
    ("store", "Local"),
    ("other", "Otro"),
]
RELATIONSHIP_CHOICES = [("owner", "Propietario"), ("tenant", "Inquilino"), ("family", "Familiar")]
PASSWORD_MIN_LENGTH = 8

# Nombre de la restricción en la base -> (campo del formulario, mensaje).
_INTEGRITY_MESSAGES: dict[str, tuple[str | None, str]] = {
    "uq_users_email": ("email", "Ya existe un usuario con ese email."),
    "uq_users_one_admin_per_building": (
        "role",
        "Ese edificio ya tiene un admin activo. Archivá el anterior antes de crear otro.",
    ),
    "uq_units_building_id_code": ("code", "Ya existe una unidad con ese código en el edificio."),
    "uq_unit_residents_active": ("user", "Ese usuario ya está vinculado a esa unidad."),
}


def _integrity_error(exc: IntegrityError) -> ModelValidationError:
    detail = str(exc.orig)
    for constraint, (field, message) in _INTEGRITY_MESSAGES.items():
        if constraint in detail:
            if field is None:
                return ModelValidationError(message)
            return ModelValidationError(**{field: message})
    return ModelValidationError(
        "No se pudo guardar: algún dato no cumple las reglas de la base. Revisá el formulario."
    )


def _choices(options: list[tuple[str, str]]) -> dict[str, Any]:
    return {"choices": options}


class BaseAdminView(ModelView):
    """Configuración común: sin borrado, sin export y errores de la base legibles."""

    can_delete = False
    can_export = False
    page_size = 50

    async def insert_model(self, request: Request, data: dict[str, Any]) -> Any:
        try:
            return await super().insert_model(request, data)
        except IntegrityError as exc:
            raise _integrity_error(exc) from exc
        except UnsupportedCountryError as exc:
            raise ModelValidationError(country_code=str(exc)) from exc

    async def update_model(self, request: Request, pk: str, data: dict[str, Any]) -> Any:
        try:
            return await super().update_model(request, pk, data)
        except IntegrityError as exc:
            raise _integrity_error(exc) from exc
        except UnsupportedCountryError as exc:
            raise ModelValidationError(country_code=str(exc)) from exc


class OrganizationAdmin(BaseAdminView, model=Organization):
    name = "Organización"
    name_plural = "Organizaciones"
    icon = "fa-solid fa-briefcase"
    column_list: ClassVar[list[Any]] = [Organization.name, Organization.status]
    column_searchable_list: ClassVar[list[Any]] = [Organization.name]
    form_columns: ClassVar[list[Any]] = [Organization.name, Organization.status]
    form_overrides: ClassVar[dict[str, Any]] = {"status": SelectField}
    form_args: ClassVar[dict[str, dict[str, Any]]] = {"status": _choices(STATUS_CHOICES)}


class BuildingAdmin(BaseAdminView, model=Building):
    name = "Edificio"
    name_plural = "Edificios"
    icon = "fa-solid fa-building"
    column_list: ClassVar[list[Any]] = [
        Building.name,
        Building.organization,
        Building.city,
        Building.country_code,
        Building.locale,
        Building.status,
    ]
    column_searchable_list: ClassVar[list[Any]] = [Building.name, Building.city]
    # locale, timezone y settings los completa el catálogo de países al crear (BE-18).
    form_columns: ClassVar[list[Any]] = [
        Building.organization,
        Building.name,
        Building.address_line,
        Building.city,
        Building.country_code,
        Building.status,
    ]
    form_overrides: ClassVar[dict[str, Any]] = {"country_code": SelectField, "status": SelectField}
    form_args: ClassVar[dict[str, dict[str, Any]]] = {
        "country_code": {
            "choices": [(code, f"{code} · {config['name']}") for code, config in COUNTRIES.items()],
            "description": "Idioma, zona horaria y retención salen del país al crear el edificio.",
        },
        "status": _choices(STATUS_CHOICES),
    }


class UnitAdmin(BaseAdminView, model=Unit):
    name = "Unidad"
    name_plural = "Unidades"
    icon = "fa-solid fa-door-closed"
    column_list: ClassVar[list[Any]] = [
        Unit.code,
        Unit.building,
        Unit.floor,
        Unit.unit_type,
        Unit.status,
    ]
    column_searchable_list: ClassVar[list[Any]] = [Unit.code]
    column_sortable_list: ClassVar[list[Any]] = [Unit.code, Unit.floor]
    form_columns: ClassVar[list[Any]] = [
        Unit.building,
        Unit.code,
        Unit.floor,
        Unit.unit_type,
        Unit.status,
    ]
    form_overrides: ClassVar[dict[str, Any]] = {"unit_type": SelectField, "status": SelectField}
    form_args: ClassVar[dict[str, dict[str, Any]]] = {
        "unit_type": _choices(UNIT_TYPE_CHOICES),
        "status": _choices(STATUS_CHOICES),
    }


class UserAdmin(BaseAdminView, model=User):
    name = "Usuario"
    name_plural = "Usuarios"
    icon = "fa-solid fa-user"
    # password_hash no aparece en la lista, el detalle ni el formulario.
    column_list: ClassVar[list[Any]] = [
        User.full_name,
        User.email,
        User.role,
        User.building,
        User.status,
        User.last_login_at,
    ]
    column_details_exclude_list: ClassVar[list[Any]] = [User.password_hash]
    column_searchable_list: ClassVar[list[Any]] = [User.email, User.full_name]
    form_columns: ClassVar[list[Any]] = [
        User.building,
        User.full_name,
        User.email,
        User.role,
        User.phone,
        User.id_document_type,
        User.id_document_number,
        User.status,
    ]
    form_overrides: ClassVar[dict[str, Any]] = {
        "role": SelectField,
        "status": SelectField,
        "id_document_type": SelectField,
    }
    form_args: ClassVar[dict[str, dict[str, Any]]] = {
        "role": _choices(ROLE_CHOICES),
        "status": _choices(STATUS_CHOICES),
        "id_document_type": {
            "choices": [("", "—")] + [(t, t) for t in sorted(all_id_document_types())],
        },
        "phone": {"description": "Formato internacional, ej. +5491122334455."},
    }

    async def scaffold_form(self, rules: Any = None) -> type[Form]:
        """Suma el campo "Contraseña". Se guarda solo el hash; nunca se muestra."""
        form_class = await super().scaffold_form(rules)
        form_class.password = PasswordField(
            "Contraseña",
            validators=[Optional(), Length(min=PASSWORD_MIN_LENGTH, max=128)],
            description="Obligatoria al crear. Al editar, dejala vacía para no cambiarla.",
        )
        return form_class

    async def on_model_change(
        self,
        data: dict[str, Any],
        model: Any,
        is_created: bool,
        request: Request,
        session: Session | AsyncSession | None = None,
    ) -> None:
        password = data.pop("password", None) or ""
        if is_created and not password:
            raise ModelValidationError(password="La contraseña es obligatoria al crear un usuario.")
        if password:
            data["password_hash"] = hash_password(password)

        data["email"] = str(data.get("email") or "").strip().lower()

        phone = str(data.get("phone") or "").strip()
        if phone:
            try:
                data["phone"] = normalize_phone_e164(phone)
            except ValueError as exc:
                raise ModelValidationError(phone=str(exc)) from exc

        doc_type = data.get("id_document_type") or None
        doc_number = str(data.get("id_document_number") or "").strip() or None
        if (doc_type is None) != (doc_number is None):
            raise ModelValidationError(
                id_document_number="Completá tipo y número de documento, o dejá los dos vacíos."
            )
        data["id_document_type"] = doc_type
        data["id_document_number"] = doc_number


class UnitResidentAdmin(BaseAdminView, model=UnitResident):
    name = "Residente de unidad"
    name_plural = "Residentes de unidades"
    icon = "fa-solid fa-people-roof"
    column_list: ClassVar[list[Any]] = [
        UnitResident.unit,
        UnitResident.user,
        UnitResident.relation_type,
        UnitResident.is_primary_contact,
        UnitResident.status,
    ]
    column_labels: ClassVar[dict[Any, str]] = {UnitResident.relation_type: "relationship"}
    form_columns: ClassVar[list[Any]] = [
        UnitResident.unit,
        UnitResident.user,
        UnitResident.relation_type,
        UnitResident.is_primary_contact,
        UnitResident.status,
    ]
    form_overrides: ClassVar[dict[str, Any]] = {"relation_type": SelectField, "status": SelectField}
    form_args: ClassVar[dict[str, dict[str, Any]]] = {
        "relation_type": _choices(RELATIONSHIP_CHOICES),
        "status": _choices(STATUS_CHOICES),
    }

    async def on_model_change(
        self,
        data: dict[str, Any],
        model: Any,
        is_created: bool,
        request: Request,
        session: Session | AsyncSession | None = None,
    ) -> None:
        """building_id sale de la unidad, y el usuario tiene que ser del mismo edificio."""
        if not isinstance(session, Session):  # el panel usa sesiones sincrónicas
            raise RuntimeError("UnitResidentAdmin necesita una sesión sincrónica.")
        unit = session.get(Unit, uuid.UUID(str(data["unit"]))) if data.get("unit") else None
        user = session.get(User, uuid.UUID(str(data["user"]))) if data.get("user") else None
        if unit is None:
            raise ModelValidationError(unit="Elegí una unidad.")
        if user is None:
            raise ModelValidationError(user="Elegí un usuario.")
        if user.building_id != unit.building_id:
            raise ModelValidationError(
                user="El usuario y la unidad tienen que ser del mismo edificio."
            )
        if user.role != "resident":
            raise ModelValidationError(
                user="Solo se vinculan a unidades usuarios con rol residente."
            )
        model.building_id = unit.building_id


ADMIN_VIEWS: list[type[BaseAdminView]] = [
    OrganizationAdmin,
    BuildingAdmin,
    UnitAdmin,
    UserAdmin,
    UnitResidentAdmin,
]
