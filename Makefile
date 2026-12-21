# Makefile - Atajos para los comandos mas usados del proyecto

# Que es esto:
#   "make" lee este archivo y ejecuta comandos por nombre. En vez de
#   acordarte de "cd backend && uv run uvicorn app.main:app --reload ...",
#   escribis "make api". Todos usan los mismos comandos.
#
# Como se lee cada bloque:
#   nombre:          <- el "target" (lo que escribis despues de "make")
#   <TAB>comando     <- lo que se ejecuta
#
# REGLA DE ORO: las lineas de comandos empiezan con un TAB, NO con espacios.
# Si usas espacios aparece el error "missing separator".
#
# Detalles utiles:
#   - "@" al principio de un comando evita que make lo imprima antes de
#     ejecutarlo (solo se ve el resultado).
#   - Cada linea corre en su propia terminal; por eso usamos
#     "cd backend && ..." en la MISMA linea.
#   - "&&" encadena comandos: el segundo corre solo si el primero salio bien.
#
# Windows: make no viene instalado. Ver docs/guias/levantar-proyecto.md.
# =============================================================================

# .PHONY indica que estos nombres son "acciones" y no archivos.
# Sin esto, si existiera un archivo llamado "test", "make test" no haria nada.
.PHONY: help install up down api migrate test lint format seed

# Si alguien escribe solo "make", se ejecuta este target y muestra la ayuda.
.DEFAULT_GOAL := help

# Muestra la lista de comandos disponibles.
help:
	@echo "Comandos disponibles:"
	@echo "  make install - instala las dependencias del backend (uv sync)"
	@echo "  make up      - levanta Postgres y Mailpit con Docker"
	@echo "  make down    - apaga los contenedores (los datos se conservan)"
	@echo "  make api     - levanta la API en http://localhost:8000"
	@echo "  make migrate - aplica migraciones de base de datos (desde BE-01)"
	@echo "  make test    - corre los tests"
	@echo "  make lint    - revisa estilo y tipos (ruff + mypy)"
	@echo "  make format  - formatea el codigo automaticamente"
	@echo "  make seed    - carga datos de prueba (pendiente)"

# Instala exactamente las versiones que dice uv.lock (crea backend/.venv).
# Correrlo despues de clonar y cada vez que alguien agregue una dependencia.
install:
	cd backend && uv sync

# Levanta los servicios del docker-compose.yml en segundo plano.
up:
	docker compose up -d

# Apaga los contenedores. Para borrar tambien los datos: docker compose down -v
down:
	docker compose down

# Levanta la API con recarga automatica al guardar archivos.
# "uv run" ejecuta el comando usando el entorno virtual del backend,
# sin tener que "activarlo" a mano. Se corta con Ctrl + C.
api:
	cd backend && uv run uvicorn app.main:app --reload --reload-dir app --port 8000

# Aplica las migraciones pendientes de Alembic a la base de datos.
# TODO(BE-01): Alembic se configura en BE-01. Hasta entonces este comando
# falla porque todavia no existe alembic.ini. Esta definido para que el
# comando final ya quede acordado.
migrate:
	cd backend && uv run alembic upgrade head

# Corre todos los tests de backend/tests/.
test:
	cd backend && uv run pytest

# Revisa el codigo SIN modificarlo (es lo que va a correr el CI):
#   ruff check          -> errores y malas practicas
#   ruff format --check -> que el formato sea el acordado
#   mypy app            -> que los tipos sean coherentes
lint:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app

# Corrige automaticamente lo que se pueda (formato y orden de imports).
# Correrlo antes de commitear ahorra fallas de "make lint".
format:
	cd backend && uv run ruff check --fix . && uv run ruff format .

# Carga datos de prueba en la base.
# TODO: el script de seed se agrega en una tarjeta posterior (usa Faker).
seed:
	@echo "Pendiente: el script de seed se agrega en una tarjeta posterior."