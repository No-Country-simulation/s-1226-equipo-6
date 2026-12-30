"""Configuración de la aplicación cargada desde variables de entorno y `.env`."""

from pathlib import Path
from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
_DEFAULT_SECRET_KEY = "cambiar-por-un-valor-aleatorio"
DEFAULT_SEED_PASSWORD = "EdiFlow2026!"


class Settings(BaseSettings):
    """Variables de entorno de EdiFlow Backend."""

    ENV: Literal["development", "test", "production"] = "development"
    DATABASE_URL: str = "postgresql+psycopg://ediflow:ediflow@localhost:5432/ediflow"
    TEST_DATABASE_URL: str = "postgresql+psycopg://ediflow:ediflow@localhost:5432/ediflow_test"
    SECRET_KEY: str = _DEFAULT_SECRET_KEY
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    FRONTEND_URL: str = "http://localhost:5173"
    SEED_DEFAULT_PASSWORD: str = DEFAULT_SEED_PASSWORD

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT_ENV, ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secret_key(self) -> Self:
        """Exige una SECRET_KEY segura de al menos 32 caracteres en producción."""
        if self.ENV == "production" and (
            not self.SECRET_KEY
            or self.SECRET_KEY == _DEFAULT_SECRET_KEY
            or len(self.SECRET_KEY) < 32
        ):
            raise ValueError(
                "SECRET_KEY debe configurarse con un valor aleatorio de al menos "
                "32 caracteres cuando ENV='production'."
            )
        return self


settings = Settings()
