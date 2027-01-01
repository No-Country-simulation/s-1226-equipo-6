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

    # --- Seguridad (SEC-01) ---
    # Orígenes que pueden llamar a la API desde el navegador, separados por coma.
    # Vacío = sin CORS (front y API en el mismo dominio, D-12). Nunca "*".
    CORS_ORIGINS: str = ""
    # Bloqueo de login: N intentos fallidos por email + IP dentro de la ventana.
    LOGIN_MAX_FAILED_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15
    # Freno general por IP (todos los intentos, con cualquier email), en memoria.
    LOGIN_IP_RATE_LIMIT_PER_MINUTE: int = 20
    # Cookie de sesión con Secure. Sin valor: True solo en producción.
    SESSION_COOKIE_SECURE: bool | None = None

    # --- Panel /admin (BE-05) ---
    # Superusuario opcional del panel, sin usuario en la base. Vacíos = desactivado.
    # Sirve para entrar la primera vez, cuando todavía no hay ningún admin cargado.
    ADMIN_SUPERUSER_EMAIL: str = ""
    ADMIN_SUPERUSER_PASSWORD: str = ""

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

    @model_validator(mode="after")
    def validate_cors_origins(self) -> Self:
        """Rechaza "*": con cookies de sesión, CORS abierto a cualquiera es inseguro."""
        if "*" in self.cors_origins:
            raise ValueError(
                'CORS_ORIGINS no puede ser "*" porque la API usa cookies. '
                "Poné los orígenes exactos, separados por coma."
            )
        return self

    @model_validator(mode="after")
    def validate_admin_superuser(self) -> Self:
        """El superusuario del panel lleva email y contraseña juntos, y en producción una larga."""
        has_email = bool(self.ADMIN_SUPERUSER_EMAIL.strip())
        has_password = bool(self.ADMIN_SUPERUSER_PASSWORD)
        if has_email != has_password:
            raise ValueError(
                "ADMIN_SUPERUSER_EMAIL y ADMIN_SUPERUSER_PASSWORD van juntos: "
                "completá los dos o dejá los dos vacíos."
            )
        if self.ENV == "production" and has_password and len(self.ADMIN_SUPERUSER_PASSWORD) < 16:
            raise ValueError(
                "ADMIN_SUPERUSER_PASSWORD debe tener al menos 16 caracteres cuando "
                "ENV='production'."
            )
        return self

    @property
    def admin_superuser_email(self) -> str | None:
        """Email del superusuario del panel en minúsculas, o None si no está configurado."""
        email = self.ADMIN_SUPERUSER_EMAIL.strip().lower()
        return email or None

    @property
    def cors_origins(self) -> list[str]:
        """CORS_ORIGINS como lista, sin espacios ni barras finales."""
        return [
            origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()
        ]

    @property
    def session_cookie_secure(self) -> bool:
        """Si la cookie de sesión lleva `Secure` (solo viaja por HTTPS)."""
        if self.SESSION_COOKIE_SECURE is not None:
            return self.SESSION_COOKIE_SECURE
        return self.ENV == "production"


settings = Settings()
