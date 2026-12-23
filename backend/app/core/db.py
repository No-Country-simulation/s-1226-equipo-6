"""Motor de base de datos, fábrica de sesiones y dependencia `get_db`."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Abre una sesión de SQLAlchemy por request y garantiza su cierre."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
