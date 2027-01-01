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

## Forma rápida: `iniciar` y `detener`

Si ya tenés instalados Docker, uv y Node.js (npm), no hace falta `make`: un solo script levanta todo.

| Sistema | Levantar | Levantar + datos de demo | Apagar (los datos quedan) |
|---|---|---|---|
| Windows | Doble clic en `iniciar.bat` | `iniciar.bat seed` | Doble clic en `detener.bat` |
| Linux / Mac | `./iniciar.sh` | `./iniciar.sh seed` | `./detener.sh` |
| Git Bash (Windows) | `./iniciar.sh` | `./iniciar.sh seed` | `./detener.sh` |

Qué hace `iniciar`, en orden:

1. Verifica que Docker esté corriendo. Si no, te pide abrir Docker Desktop y termina.
2. Si no existe `.env`, lo crea desde `.env.example` y te avisa que revises los valores.
3. Levanta Postgres y Mailpit (`docker compose up -d --wait`) y espera a que estén listos.
4. Instala las dependencias del backend (`uv sync`) y aplica las migraciones (`make migrate`).
5. Con `seed`, carga los datos de demo (`make seed`). Sin `seed` no carga nada.
6. Levanta la API en http://localhost:8000 y el front en http://localhost:5173. La primera vez corre `npm install`.
7. Abre el navegador en el front, en Swagger (http://localhost:8000/docs) y en Mailpit (http://localhost:8025).

Detalles:

- En Windows, la API y el front quedan en dos ventanas nuevas: **EdiFlow API** y **EdiFlow Front**. Ahí se ven los logs. En Linux y Mac corren en segundo plano y los logs quedan en `.ediflow/logs/`.
- Correrlo dos veces no duplica nada: si la API o el front ya responden, no los vuelve a levantar.
- `detener` apaga la API, el front y los contenedores con `docker compose down` (sin `-v`), así que **los datos se conservan**.
- Si no tenés npm, levanta solo el backend y te avisa.
- En Git Bash, `iniciar.sh` llama a `iniciar.bat`, así que el comportamiento es el mismo que con doble clic.

Si preferís ir paso a paso, seguí la sección 3.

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

## 5. Panel de administración (`/admin`)

El panel sirve para cargar los datos base sin pantallas de front (BE-05): organizaciones, edificios, unidades, usuarios y residentes de cada unidad.

1. Levantá la API (`make api` o `iniciar`) y cargá el seed si todavía no lo hiciste (`make seed`).
2. Abrí http://localhost:8000/admin.
3. Entrá con el admin del seed: `admin@ediflow.dev` y la contraseña de `SEED_DEFAULT_PASSWORD` (por defecto `EdiFlow2026!`).

Quién puede entrar:

- Solo un usuario con `role = admin`, activo y de un edificio activo. Recepción y residentes reciben "Invalid credentials".
- O el **superusuario** del `.env` (`ADMIN_SUPERUSER_EMAIL` y `ADMIN_SUPERUSER_PASSWORD`), si lo completaste. Sirve para entrar la primera vez, cuando todavía no hay ningún admin en la base. Vacío = desactivado.
- Los intentos fallidos cuentan para el bloqueo de SEC-01: con 5 fallos en 15 minutos el usuario queda bloqueado (ver [Seguridad](seguridad.md)).

Orden para cargar un edificio desde cero:

1. **Organizaciones** → crear (si no existe).
2. **Edificios** → crear, eligiendo la organización y el país. El idioma, la zona horaria y la retención de visitantes se completan solos según el país (BE-18).
3. **Unidades** → crear, eligiendo el edificio.
4. **Usuarios** → crear con rol `Residente` y una contraseña (mínimo 8 caracteres). Se guarda solo el hash; al editar, dejá la contraseña vacía para no cambiarla.
5. **Residentes de unidades** → vincular el usuario con la unidad. El usuario y la unidad tienen que ser del mismo edificio.

Reglas del panel:

- **No se borra nada.** Para dar de baja algo, cambiá su estado a `Inactivo (archivado)`.
- **No se ve ningún hash de contraseña**, ni en listas, ni en el detalle, ni en el formulario.
- **No se exporta a CSV**, para no bajar listas con datos personales.
- Un edificio tiene **un solo admin activo**. Para cambiarlo, archivá el anterior primero.
- La sesión del panel usa su propia cookie (`ediflow_admin`, solo en `/admin`) y dura 8 horas. No se mezcla con la cookie `session` de la API.
- Un admin ve los datos de **todos** los edificios en el panel (es una herramienta de carga para el equipo, no para clientes).

## 6. Comandos útiles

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
| `make migrate` | Aplica migraciones pendientes de Alembic |
| `make seed` | Carga datos base de prueba (idempotente, Faker) |

## 7. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `port is already allocated` (5432) | Ya tenés un PostgreSQL instalado usando ese puerto | Apagalo, o cambiá en `docker-compose.yml` el puerto a `"5433:5432"` y en `.env` la URL a `localhost:5433` |
| `Makefile: *** missing separator` | El Makefile tiene espacios en lugar de TAB | Reemplazá los espacios iniciales por un TAB |
| `make: command not found` / `make no se reconoce...` | make no está instalado | Ver sección 2 (Windows: `winget install --id ezwinports.make -e`) |
| `winget install GnuWin32.Make` falla con `0x800704c7` ("The operation was canceled by the user") | El instalador pide permisos de administrador y no se aceptaron. No es un error del proyecto | Usá `winget install --id ezwinports.make -e`, que no pide permisos |
| `make --version` no se reconoce justo después de instalarlo | La terminal abierta todavía tiene el PATH viejo | Cerrá VS Code por completo y volvé a abrirlo |
| `'uv' no se reconoce como un comando interno o externo` (o `uv: command not found`) | uv no está instalado o la terminal no tiene el PATH nuevo | Instalalo con `winget install --id astral-sh.uv -e` y reiniciá VS Code. En macOS/Linux, cerrá y volvé a abrir la terminal |
| `Cannot connect to the Docker daemon` | Docker no está abierto | Abrí Docker Desktop y esperá a que diga "Engine running" (o `sudo systemctl start docker` en Linux) |
| `iniciar.sh` falla con `$'\r': command not found` | El archivo quedó con finales de línea de Windows (CRLF) | En VS Code, abajo a la derecha, cambiá `CRLF` por `LF` y guardá. `.gitattributes` lo evita en los clones nuevos |
| `./iniciar.sh: Permission denied` | El script no tiene permiso de ejecución | `chmod +x iniciar.sh detener.sh`, o correlo con `bash iniciar.sh` |
| `iniciar` dice que el front no respondió a tiempo | El puerto 5173 está ocupado por otro programa, o `npm install` falló | Cerrá el otro programa y mirá la ventana **EdiFlow Front** (o `.ediflow/logs/front.log`) |
| `{"detail":"Not Found"}` al abrir http://127.0.0.1:8000/ | No hay ruta en la raíz. Es normal | Usá http://localhost:8000/docs |
| `make lint` falla con `W292 No newline at end of file` | Algún archivo `.py` no termina con un salto de línea | Corré `make format` y después `make lint` de nuevo |
| En el log de `make api` aparece `WatchFiles detected changes in '.venv\...'` y un `KeyboardInterrupt` | El modo `--reload` detectó cambios y reinició el servidor | Es normal: el servidor vuelve a arrancar solo. `make api` ahora vigila solo la carpeta `app/` para reducir este ruido |
| `ModuleNotFoundError: No module named 'app'` | Uvicorn se ejecutó fuera de `backend/` o falta `app/__init__.py` | Usá `make api` desde la raíz |
| No aparece la base `ediflow_test` | El volumen ya existía y el script de inicio no se volvió a ejecutar | `docker compose down -v` y después `make up` (borra los datos locales) |
| En `/admin` aparece "Invalid credentials" con el usuario correcto | El usuario no es `admin`, está inactivo, o quedó bloqueado por 5 intentos fallidos | Revisá el rol en la base. Si quedó bloqueado, esperá 15 minutos o borrá los fallos con `docker compose exec db psql -U ediflow -c "delete from login_attempts"` |

## 8. Qué falta todavía

- `BE-06b`: datos demo de visitas, reservas y solicitudes en `app/seed.py`. Los paquetes demo ya los carga `seed_packages()` (BE-08).