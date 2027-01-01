"""CORS: qué orígenes pueden llamar a la API desde el navegador (SEC-01).

Con front y API en el mismo dominio (D-12) no hace falta CORS. Se usa en desarrollo
si el front corre en otro puerto sin el proxy de Vite, o si algún día se separan.
Los orígenes salen de `CORS_ORIGINS`: cada instancia los ajusta sin tocar código.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

ALLOWED_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
ALLOWED_HEADERS = ["Content-Type", "X-Requested-With"]


def setup_cors(app: FastAPI, origins: list[str]) -> None:
    """Agrega CORSMiddleware con cookies solo para los orígenes listados.

    Sin orígenes no agrega nada: el navegador bloquea cualquier llamada de otro dominio.
    """
    if not origins:
        return
    if "*" in origins:
        raise ValueError('CORS no puede permitir "*" junto con cookies.')
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=ALLOWED_METHODS,
        allow_headers=ALLOWED_HEADERS,
    )
