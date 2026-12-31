#!/usr/bin/env bash
# iniciar.sh - Levanta EdiFlow en local con un solo comando (INF-04)
#
# Uso (desde la raiz del repo):
#   ./iniciar.sh          -> levanta todo
#   ./iniciar.sh seed     -> levanta todo y carga los datos de demo (make seed)
#
# Que hace, en orden:
#   1. Verifica que Docker este corriendo y que esten uv y npm.
#   2. Si no existe .env, lo copia desde .env.example.
#   3. Levanta Postgres y Mailpit (docker compose up -d) y espera a que esten listos.
#   4. Instala dependencias del backend y aplica las migraciones.
#   5. Levanta la API (puerto 8000) y el front (puerto 5173) en segundo plano.
#   6. Abre el navegador en el front, en Swagger y en Mailpit.
#
# Para apagar todo: ./detener.sh (no borra los datos).
# En Windows (Git Bash) este script llama a iniciar.bat, que hace lo mismo.

set -euo pipefail
cd "$(dirname "$0")"

case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*)
    export EDIFLOW_NO_PAUSE=1
    exec cmd.exe //c iniciar.bat "$@"
    ;;
esac

API_URL="http://localhost:8000"
FRONT_URL="http://localhost:5173"
MAILPIT_URL="http://localhost:8025"
RUN_DIR=".ediflow"
LOG_DIR="$RUN_DIR/logs"

fail() {
  echo ""
  echo "[ERROR] $1"
  exit 1
}

is_up() {
  curl -sf --max-time 2 -o /dev/null "$1"
}

wait_for() {
  local url="$1" name="$2" tries="${3:-60}"
  for _ in $(seq 1 "$tries"); do
    if is_up "$url"; then
      echo "      $name listo."
      return 0
    fi
    sleep 1
  done
  echo "      [AVISO] $name no respondio a tiempo. Mira $LOG_DIR/."
  return 1
}

open_url() {
  # En Mac se usa "open". En Linux no: ahi "open" puede ser otro programa (openvt).
  if [ "$(uname -s)" = "Darwin" ]; then
    open "$1"
  elif command -v xdg-open > /dev/null 2>&1; then
    xdg-open "$1" > /dev/null 2>&1 || true
  else
    echo "      Abri a mano: $1"
  fi
}

echo "== EdiFlow: iniciando =="

echo "[1/6] Verificando herramientas..."
command -v docker > /dev/null 2>&1 || fail "Docker no esta instalado. Ver docs/guias/levantar-proyecto.md."
docker info > /dev/null 2>&1 || fail "Docker no esta corriendo. Abri Docker Desktop (o 'sudo systemctl start docker'), espera a que diga 'Engine running' y volve a ejecutar ./iniciar.sh."
command -v uv > /dev/null 2>&1 || fail "uv no esta instalado. Ver docs/guias/levantar-proyecto.md."
command -v curl > /dev/null 2>&1 || fail "curl no esta instalado."
HAS_NPM=1
command -v npm > /dev/null 2>&1 || HAS_NPM=0
if [ "$HAS_NPM" = 0 ]; then
  echo "      [AVISO] npm no esta instalado: se levanta solo el backend."
fi

echo "[2/6] Revisando .env..."
if [ ! -f .env ]; then
  cp .env.example .env
  echo "      [AVISO] Se creo .env desde .env.example. Revisa los valores (por ejemplo SECRET_KEY)."
fi

echo "[3/6] Levantando Postgres y Mailpit..."
docker compose up -d --wait || fail "docker compose no pudo levantar los servicios. Mira 'docker compose logs'."

echo "[4/6] Instalando dependencias y aplicando migraciones..."
(cd backend && uv sync --quiet && uv run alembic upgrade head) || fail "Fallaron las migraciones."
if [ "${1:-}" = "seed" ]; then
  echo "      Cargando datos de demo..."
  (cd backend && uv run python -m app.seed) || fail "Fallo el seed."
fi

echo "[5/6] Levantando la API y el front..."
mkdir -p "$LOG_DIR"
# set -m: cada proceso en segundo plano queda en su propio grupo, asi detener.sh
# puede apagarlo junto con sus hijos (uvicorn, vite).
set -m
if is_up "$API_URL/api/health"; then
  echo "      La API ya estaba corriendo."
else
  (cd backend && exec uv run uvicorn app.main:app --reload --reload-dir app --port 8000) \
    > "$LOG_DIR/api.log" 2>&1 &
  echo $! > "$RUN_DIR/api.pid"
fi
if [ "$HAS_NPM" = 1 ]; then
  if is_up "$FRONT_URL"; then
    echo "      El front ya estaba corriendo."
  else
    if [ ! -d frontend/node_modules ]; then
      echo "      Instalando dependencias del front (solo la primera vez)..."
      (cd frontend && npm install --silent) || fail "Fallo npm install."
    fi
    (cd frontend && exec npm run dev -- --port 5173 --strictPort) > "$LOG_DIR/front.log" 2>&1 &
    echo $! > "$RUN_DIR/front.pid"
  fi
fi
set +m

wait_for "$API_URL/api/health" "API" || true
if [ "$HAS_NPM" = 1 ]; then
  wait_for "$FRONT_URL" "Front" || true
fi

echo "[6/6] Abriendo el navegador..."
if [ "$HAS_NPM" = 1 ]; then
  open_url "$FRONT_URL"
fi
open_url "$API_URL/docs"
open_url "$MAILPIT_URL"

echo ""
echo "== EdiFlow esta corriendo =="
echo "   Front:   $FRONT_URL"
echo "   Swagger: $API_URL/docs"
echo "   Mailpit: $MAILPIT_URL"
echo "   Logs:    $LOG_DIR/"
echo "   Para apagar: ./detener.sh"