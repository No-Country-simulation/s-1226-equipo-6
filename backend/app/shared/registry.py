"""Registro de modelos: importa todos los modelos para que Base.metadata los conozca.

Lo usan Alembic (alembic/env.py) y los tests (tests/conftest.py).
Cada módulo nuevo con modelos se agrega acá.
"""

from app.activity.models import ActivityLog
from app.auth.models import LoginAttempt
from app.buildings.models import Building, Unit, UnitResident
from app.organizations.models import Organization
from app.packages.models import Package
from app.users.models import User

__all__ = [
    "ActivityLog",
    "Building",
    "LoginAttempt",
    "Organization",
    "Package",
    "Unit",
    "UnitResident",
    "User",
]
