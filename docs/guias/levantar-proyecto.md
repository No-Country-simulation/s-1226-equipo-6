# Guía: levantar EdiFlow en tu computadora

Esta guía está pensada para alguien que nunca vio el proyecto. Si seguís los pasos en orden, al final vas a tener la base de datos, el servidor de mails de prueba y la API funcionando.

## 1. Requisitos

| Herramienta | Para qué se usa | Instalación | Verificar |
|---|---|---|---|
| Git | Descargar el código y versionarlo | https://git-scm.com/downloads | `git --version` |
| Docker | Correr PostgreSQL y Mailpit sin instalarlos | https://docs.docker.com/get-docker/ | `docker compose version` |
| uv | Instalar Python y las dependencias del backend | ver sección 2 o https://docs.astral.sh/uv/getting-started/installation/ | `uv --version` |
| make | Atajos de comandos (`make up`, `make api`...) | ver sección 2 | `make --version` |

No hace falta instalar Python ni PostgreSQL a mano: uv descarga Python y Docker corre Postgres.

## 2. Según tu sistema operativo

### Windows

Probado en Windows 11 con la terminal integrada de VS Code (PowerShell).

- Instalá **Docker Desktop** y activá la opción de usar **WSL 2** cuando te lo pregunte.
- **make** no viene instalado. Elegí una opción:
  - **Recomendada:** `winget install --id ezwinports.make -e`. No pide permisos de administrador.
  - **Alternativa:** `winget install GnuWin32.Make`. Pide permisos de administrador; si no los aceptás, falla con el error `0x800704c7`.
  - **Otra alternativa:** trabajar dentro de **WSL 2** (Ubuntu) e instalar make con `sudo apt install make`. Ahí todos los comandos de esta guía funcionan igual que en Linux.
- **uv**:
  - **Recomendada:** `winget install --id astral-sh.uv -e`.
  - **Si falla:** `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`.

> **Importante:** después de instalar make o uv, **cerrá VS Code por completo y volvé a abrirlo**. Cerrar solo la terminal no alcanza: las terminales que ya estaban abiertas no reciben el PATH nuevo y el comando sigue sin reconocerse.

Verificá:

```powershell
make --version   # debe mostrar "GNU Make 4.4.1 ... Built for Windows32"
uv --version
```

- Si no podés instalar make, cada target del `Makefile` muestra el comando equivalente: podés copiarlo y ejecutarlo directo. Si lo ejecutás a mano en **Windows PowerShell 5.1**, puede que `&&` no funcione. En ese caso corré cada parte por separado (por ejemplo, `cd backend` y después `uv sync`). Con `make` esto no pasa, porque make ejecuta las recetas con su propia shell.

### macOS

- Instalá **Docker Desktop**.
- uv: `brew install uv`.
- `make` ya viene con las herramientas de desarrollo. Si no está: `xcode-select --install`.

### Linux

- Instalá **Docker Engine** y el plugin de Compose.
- Para usar Docker sin `sudo`: `sudo usermod -aG docker $USER` y cerrá sesión y volvé a entrar.
- `make`: `sudo apt install make` (Debian/Ubuntu).

## 3. Pasos para levantar el proyecto

Todos los comandos se ejecutan desde la **raíz del repositorio**, salvo que se indique otra cosa.

> **Antes de `make up`:** Docker Desktop tiene que estar **abierto y corriendo** (en Windows y macOS, el ícono de la ballena tiene que indicar "Engine running"). Si no, `make up` falla con `Cannot connect to the Docker daemon`.

```bash
# 1. Clonar el repositorio y entrar a la carpeta
git clone <URL-del-repo>
cd s-1226-equipo-6

# 2. Crear tu archivo de configuración a partir de la plantilla
cp .env.example .env

# 3. Levantar PostgreSQL y Mailpit (la primera vez descarga las imágenes)
make up

# 4. Instalar las dependencias del backend
make install

# 5. Levantar la API (deja esta terminal abierta; se corta con Ctrl + C)
make api
```

Qué deberías ver:

- `make up`: se descargan las imágenes `postgres:16` y `axllent/mailpit`, se crean la red, el volumen y los contenedores `ediflow-db` y `ediflow-mailpit`.
- `make api`: en el log aparecen `Uvicorn running on http://127.0.0.1:8000` y `Application startup complete`.

## 4. Verificar que todo funciona

Abrí **otra terminal** y probá:

| Qué verificar | Cómo | Resultado esperado |
|---|---|---|
| Documentación de la API (**verificación principal**) | Abrir http://localhost:8000/docs | Página de Swagger con la lista de endpoints |
| La API responde | Abrir http://localhost:8000/api/health, o `curl -i http://localhost:8000/api/health` (en PowerShell: `curl.exe -i ...`) | `200 OK` y `{"status":"ok"}` |
| Mailpit | Abrir http://localhost:8025 | Bandeja de entrada vacía |
| Contenedores | `docker compose ps` | `ediflow-db` (healthy) y `ediflow-mailpit` corriendo |
| Bases de datos | `docker compose exec db psql -U ediflow -c "\l"` | Aparecen `ediflow` y `ediflow_test` |
| Tests | `make test` | Todos pasan (puede aparecer un warning, ver abajo) |
| Lint | `make lint` | Sin errores |

Notas:

- **Si abrís http://127.0.0.1:8000/ (la raíz) aparece `{"detail":"Not Found"}` con un 404. Es normal:** la API no tiene una ruta en `/`. Todas las rutas empiezan con `/api`. Usá `/docs` o `/api/health`.
- **En PowerShell, `curl` no es el curl real:** es un alias de `Invoke-WebRequest` y se comporta distinto. Usá `curl.exe` o abrí la URL en el navegador.
- **Warning esperado en `make test`:** puede aparecer un `StarletteDeprecationWarning` relacionado con `httpx`. Viene de una librería, no de nuestro código, y no hace fallar los tests.

## 5. Comandos útiles

| Comando | Qué hace |
|---|---|
| `make help` | Muestra todos los comandos |
| `make install` | Instala o actualiza las dependencias del backend |
| `make up` | Levanta Postgres y Mailpit |
| `make down` | Apaga los contenedores (los datos se conservan) |
| `make api` | Levanta la API en http://localhost:8000 |
| `make test` | Corre los tests |
| `make lint` | Revisa estilo y tipos |
| `make format` | Corrige el formato automáticamente |
| `make migrate` | Aplica migraciones (disponible desde BE-01) |
| `make seed` | Carga datos de prueba (pendiente) |

## 6. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `port is already allocated` (5432) | Ya tenés un PostgreSQL instalado usando ese puerto | Apagalo, o cambiá en `docker-compose.yml` el puerto a `"5433:5432"` y en `.env` la URL a `localhost:5433` |
| `Makefile: *** missing separator` | El Makefile tiene espacios en lugar de TAB | Reemplazá los espacios iniciales por un TAB |
| `make: command not found` / `make no se reconoce...` | make no está instalado | Ver sección 2 (Windows: `winget install --id ezwinports.make -e`) |
| `winget install GnuWin32.Make` falla con `0x800704c7` ("The operation was canceled by the user") | El instalador pide permisos de administrador y no se aceptaron. No es un error del proyecto | Usá `winget install --id ezwinports.make -e`, que no pide permisos |
| `make --version` no se reconoce justo después de instalarlo | La terminal abierta todavía tiene el PATH viejo | Cerrá VS Code por completo y volvé a abrirlo |
| `'uv' no se reconoce como un comando interno o externo` (o `uv: command not found`) | uv no está instalado o la terminal no tiene el PATH nuevo | Instalalo con `winget install --id astral-sh.uv -e` y reiniciá VS Code. En macOS/Linux, cerrá y volvé a abrir la terminal |
| `Cannot connect to the Docker daemon` | Docker no está abierto | Abrí Docker Desktop y esperá a que diga "Engine running" (o `sudo systemctl start docker` en Linux) |
| `{"detail":"Not Found"}` al abrir http://127.0.0.1:8000/ | No hay ruta en la raíz. Es normal | Usá http://localhost:8000/docs |
| `make lint` falla con `W292 No newline at end of file` | Algún archivo `.py` no termina con un salto de línea | Corré `make format` y después `make lint` de nuevo |
| En el log de `make api` aparece `WatchFiles detected changes in '.venv\...'` y un `KeyboardInterrupt` | El modo `--reload` detectó cambios y reinició el servidor | Es normal: el servidor vuelve a arrancar solo. `make api` ahora vigila solo la carpeta `app/` para reducir este ruido |
| `ModuleNotFoundError: No module named 'app'` | Uvicorn se ejecutó fuera de `backend/` o falta `app/__init__.py` | Usá `make api` desde la raíz |
| No aparece la base `ediflow_test` | El volumen ya existía y el script de inicio no se volvió a ejecutar | `docker compose down -v` y después `make up` (borra los datos locales) |

## 7. Qué falta todavía

- `make migrate`: falla hasta que se configure Alembic. TODO(BE-01).
- `make seed`: solo muestra un aviso; el script de datos de prueba llega en una tarjeta posterior.
- `frontend/`: carpeta reservada, la inicializa FE-01.