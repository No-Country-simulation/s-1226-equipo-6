#!/usr/bin/env bash
# detener.sh - Apaga EdiFlow (INF-04). NO borra los datos de la base.
#
# Apaga la API y el front que levanto iniciar.sh y despues los contenedores
# (docker compose down, sin -v). Para borrar tambien los datos:
#   docker compose down -v
# En Windows (Git Bash) este script llama a detener.bat.

set -euo pipefail
cd "$(dirname "$0")"

case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*)
    export EDIFLOW_NO_PAUSE=1
    exec cmd.exe //c detener.bat
    ;;
esac

echo "== EdiFlow: deteniendo =="

for name in api front; do
  pid_file=".ediflow/$name.pid"
  if [ -f "$pid_file" ]; then
    pid="$(cat "$pid_file")"
    # El "-" antes del pid apaga todo el grupo (uv + uvicorn, npm + vite).
    kill -- "-$pid" > /dev/null 2>&1 || kill "$pid" > /dev/null 2>&1 || true
    rm -f "$pid_file"
    echo "   $name apagado."
  fi
done

if command -v docker > /dev/null 2>&1 && docker info > /dev/null 2>&1; then
  docker compose down
else
  echo "   Docker no esta corriendo: no hay contenedores que apagar."
fi

echo "== Listo. Los datos se conservan. Para volver a levantar: ./iniciar.sh =="