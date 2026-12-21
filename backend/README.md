# EdiFlow — Backend

API REST de **EdiFlow** construida con **FastAPI**, **SQLAlchemy 2**, **Alembic** y **PostgreSQL 16**.

## Inicio rápido

La guía paso a paso completa (Windows, macOS y Linux) está en [`docs/guias/levantar-proyecto.md`](../docs/guias/levantar-proyecto.md).

Desde la **raíz del repositorio**:

```bash
cp .env.example .env
make up       # Levanta PostgreSQL 16 y Mailpit en Docker
make install  # Instala las dependencias del backend
make api      # Inicia la API en http://localhost:8000
```

## Verificación

- **Health check:** `GET http://localhost:8000/api/health` → `{"status": "ok"}`
- **Documentación interactiva (Swagger):** `http://localhost:8000/docs`
- **Tests:** `make test`
- **Lint y tipado (`ruff` + `mypy`):** `make lint`

## Referencias

- [Convenciones de la API](../docs/05-api.md)
- [Máquinas de estado](../docs/04-flujos/README.md)
- [Modelo de datos (DER)](../docs/03-modelo-datos.md)
- [Guía de contribución](../CONTRIBUTING.md)
