"""Excepciones de dominio y manejadores HTTP alineados con `docs/05-api.md`."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

_VALIDATION_LOC_SOURCES = frozenset({"body", "query", "path", "header", "cookie"})

_HTTP_STATUS_CODES: dict[int, str] = {
    status.HTTP_400_BAD_REQUEST: "BAD_REQUEST",
    status.HTTP_401_UNAUTHORIZED: "UNAUTHORIZED",
    status.HTTP_403_FORBIDDEN: "FORBIDDEN_ROLE",
    status.HTTP_404_NOT_FOUND: "RESOURCE_NOT_FOUND",
    status.HTTP_405_METHOD_NOT_ALLOWED: "METHOD_NOT_ALLOWED",
    status.HTTP_409_CONFLICT: "CONFLICT",
    status.HTTP_429_TOO_MANY_REQUESTS: "TOO_MANY_REQUESTS",
}


class DomainError(Exception):
    """Excepción base de dominio traducible a respuesta JSON estándar."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    default_code: str = "DOMAIN_ERROR"
    default_detail: str = "No se pudo procesar la solicitud."

    def __init__(
        self,
        detail: str | None = None,
        *,
        code: str | None = None,
        status_code: int | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.detail = detail or self.default_detail
        self.code = code or self.default_code
        self.headers = headers
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.detail)


class Unauthorized(DomainError):
    """Sin sesión, token inválido o vencido, o usuario inactivo (401)."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_code = "UNAUTHORIZED"
    default_detail = "No autenticado."


class NotFound(DomainError):
    """Recurso inexistente o perteneciente a otro edificio (404)."""

    status_code = status.HTTP_404_NOT_FOUND
    default_code = "RESOURCE_NOT_FOUND"
    default_detail = "El recurso solicitado no existe."


class Forbidden(DomainError):
    """Rol autenticado sin permisos para realizar la acción (403)."""

    status_code = status.HTTP_403_FORBIDDEN
    default_code = "FORBIDDEN_ROLE"
    default_detail = "No tienes permisos para realizar esta acción."


class Conflict(DomainError):
    """Conflicto de estado o violación de regla de negocio (409)."""

    status_code = status.HTTP_409_CONFLICT
    default_code = "CONFLICT"
    default_detail = "Conflicto con el estado actual del recurso."


class TooManyAttempts(DomainError):
    """Demasiados intentos de login fallidos para un email desde una IP (429, SEC-01)."""

    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = "TOO_MANY_ATTEMPTS"
    default_detail = "Demasiados intentos fallidos. Probá de nuevo más tarde."


async def _handle_domain_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": exc.code},
        headers=exc.headers,
    )


async def _handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = []
    for err in exc.errors():
        raw_loc = [str(part) for part in err.get("loc", ())]
        if raw_loc and raw_loc[0] in _VALIDATION_LOC_SOURCES:
            raw_loc = raw_loc[1:]
        field = ".".join(raw_loc) if raw_loc else "request"
        errors.append({"field": field, "message": str(err.get("msg", "Valor inválido."))})

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": "Los datos enviados no son válidos.",
            "code": "VALIDATION_ERROR",
            "errors": errors,
        },
    )


async def _handle_http_exception(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = _HTTP_STATUS_CODES.get(exc.status_code, "HTTP_ERROR")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": str(exc.detail), "code": code},
        headers=exc.headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Registra los handlers de excepciones de dominio, validación y HTTP en FastAPI."""
    app.add_exception_handler(DomainError, _handle_domain_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
