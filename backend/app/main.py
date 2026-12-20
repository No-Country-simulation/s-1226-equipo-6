"""Punto de entrada de la API de EdiFlow.

Como se ejecuta (desde la carpeta backend/):
    uv run uvicorn app.main:app --reload --port 8000

Que significa "app.main:app":
    app   -> la carpeta/paquete "app"
    main  -> este archivo, main.py
    :app  -> la variable "app" de abajo (la aplicacion FastAPI)

"--reload" hace que el servidor se reinicie solo cada vez que guardas un
archivo. Es comodo para desarrollar; en produccion no se usa.

Con el servidor corriendo:
    http://localhost:8000/api/health -> chequeo de salud
    http://localhost:8000/docs       -> documentacion interactiva automatica
"""

from fastapi import FastAPI

# Creamos la aplicacion. Es el objeto central: todas las rutas se "cuelgan"
# de el. El "title" y la "version" aparecen en la pagina /docs.
app = FastAPI(
    title="EdiFlow API",
    version="0.1.0",
    description="API para la gestion de edificios residenciales.",
)


# El "decorador" @app.get registra la funcion de abajo como la respuesta a un
# pedido HTTP GET a la ruta /api/health.
#   - Todas las rutas del proyecto empiezan con /api (asi el frontend y el
#     backend no se confunden). Mas adelante, en BE-01, conviene agruparlas
#     con un APIRouter(prefix="/api") para no repetir el prefijo.
#   - "tags" agrupa la ruta en una seccion dentro de /docs.
@app.get("/api/health", tags=["sistema"])
def health() -> dict[str, str]:
    """Indica si la API esta viva.

    Lo usan las personas (para probar rapido), los tests y, en el futuro,
    los servicios de despliegue para saber si la app responde.

    "-> dict[str, str]" es un type hint: avisa que la funcion devuelve un
    diccionario con claves y valores de texto. mypy lo verifica.
    """
    # FastAPI convierte automaticamente el diccionario en JSON
    # y responde con codigo 200 (OK).
    return {"status": "ok"}
