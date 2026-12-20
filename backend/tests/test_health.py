"""Tests del endpoint de salud.

Como se corren (desde la raiz del repo):
    make test
o desde backend/:
    uv run pytest

Como funciona pytest:
    - Busca archivos que empiecen con "test_" dentro de tests/.
    - Ejecuta cada funcion que empiece con "test_".
    - Cada "assert" es una afirmacion: si es falsa, el test falla y pytest
      muestra que valor esperaba y cual recibio.

Por que este test existe en INF-01:
    pytest termina con error si no encuentra NINGUN test. Con este, "make test"
    pasa desde el primer dia y el CI puede estar en verde.
"""

from fastapi.testclient import TestClient

from app.main import app

# TestClient simula un navegador/cliente HTTP. Le "habla" a la app
# directamente en memoria, sin necesidad de levantar uvicorn ni abrir puertos.
client = TestClient(app)


def test_health_responde_200_y_status_ok() -> None:
    # Hacemos un GET a la ruta, igual que haria el navegador o curl.
    response = client.get("/api/health")

    # 200 = el pedido salio bien.
    assert response.status_code == 200
    # El cuerpo de la respuesta tiene que ser exactamente este JSON.
    assert response.json() == {"status": "ok"}
