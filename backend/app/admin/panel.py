"""Monta el panel SQLAdmin en /admin (BE-05). Se llama una vez desde app/main.py."""

from fastapi import FastAPI
from sqladmin import Admin

from app.admin.auth import AdminAuth
from app.admin.views import ADMIN_VIEWS
from app.core.db import engine


def setup_admin(app: FastAPI) -> Admin:
    """Crea el panel con login propio y registra una vista por modelo."""
    admin = Admin(
        app,
        engine,
        base_url="/admin",
        title="EdiFlow · Admin",
        authentication_backend=AdminAuth(),
    )
    for view in ADMIN_VIEWS:
        admin.add_view(view)
    return admin
