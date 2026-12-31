"""Fixtures compartidas de pytest contra `ediflow_test` con rollback por test."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.rate_limit import login_rate_limiter
from app.main import app
from app.shared import registry  # noqa: F401
from app.shared.models import Base


@pytest.fixture(scope="session")
def test_engine() -> Generator[Engine, None, None]:
    """Crea las tablas del metadata en `ediflow_test` una vez por sesión de tests."""
    engine = create_engine(settings.TEST_DATABASE_URL, pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Abre una transacción aislada por test y hace rollback al finalizar.

    Usa `join_transaction_mode="create_savepoint"` (SQLAlchemy 2) para que
    cualquier `session.commit()` ejecutado por el código bajo de prueba que crea un
    SAVEPOINT y quede completamente revertido al terminar el test.
    """
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Cliente HTTP de pruebas con `get_db` apuntando a la sesión transaccional."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if previous_override is not None:
            app.dependency_overrides[get_db] = previous_override
        else:
            app.dependency_overrides.pop(get_db, None)


@pytest.fixture(autouse=True)
def _reset_login_rate_limit() -> Generator[None, None, None]:
    """Cada test arranca con el contador de intentos de login en cero (BE-04)."""
    login_rate_limiter.reset()
    yield
    login_rate_limiter.reset()
