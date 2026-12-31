@echo off
rem iniciar.bat - Levanta EdiFlow en local con doble clic (INF-04)
rem
rem Uso:
rem   Doble clic en iniciar.bat     -> levanta todo
rem   iniciar.bat seed              -> levanta todo y carga los datos de demo (make seed)
rem
rem Que hace, en orden:
rem   1. Verifica que Docker este corriendo y que esten uv y npm.
rem   2. Si no existe .env, lo copia desde .env.example.
rem   3. Levanta Postgres y Mailpit (docker compose up -d) y espera a que esten listos.
rem   4. Instala dependencias del backend y aplica las migraciones.
rem   5. Abre la API (puerto 8000) y el front (puerto 5173) en dos ventanas nuevas.
rem   6. Abre el navegador en el front, en Swagger y en Mailpit.
rem
rem Para apagar todo: detener.bat (no borra los datos).

setlocal
cd /d "%~dp0"

set "API_URL=http://localhost:8000"
set "FRONT_URL=http://localhost:5173"
set "MAILPIT_URL=http://localhost:8025"

echo == EdiFlow: iniciando ==

echo [1/6] Verificando herramientas...
where docker >nul 2>nul
if errorlevel 1 (
  echo.
  echo [ERROR] Docker no esta instalado. Ver docs\guias\levantar-proyecto.md.
  goto :fail
)
docker info >nul 2>nul
if errorlevel 1 (
  echo.
  echo [ERROR] Docker no esta corriendo.
  echo         Abri Docker Desktop, espera a que diga "Engine running" y volve a ejecutar iniciar.bat.
  goto :fail
)
where uv >nul 2>nul
if errorlevel 1 (
  echo.
  echo [ERROR] uv no esta instalado: winget install --id astral-sh.uv -e
  echo         Despues cerra y volve a abrir la terminal.
  goto :fail
)
set "HAS_NPM=1"
where npm >nul 2>nul
if errorlevel 1 (
  set "HAS_NPM=0"
  echo       [AVISO] npm no esta instalado: se levanta solo el backend.
)

echo [2/6] Revisando .env...
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo       [AVISO] Se creo .env desde .env.example. Revisa los valores, por ejemplo SECRET_KEY.
)

echo [3/6] Levantando Postgres y Mailpit...
docker compose up -d --wait
if errorlevel 1 (
  echo.
  echo [ERROR] docker compose no pudo levantar los servicios. Mira "docker compose logs".
  goto :fail
)

echo [4/6] Instalando dependencias y aplicando migraciones...
pushd backend
uv sync --quiet
if errorlevel 1 goto :fail_migrate
uv run alembic upgrade head
if errorlevel 1 goto :fail_migrate
if /i "%~1"=="seed" (
  echo       Cargando datos de demo...
  uv run python -m app.seed
  if errorlevel 1 goto :fail_migrate
)
popd

echo [5/6] Levantando la API y el front...
curl.exe -sf --max-time 2 -o nul "%API_URL%/api/health"
if errorlevel 1 (
  start "EdiFlow API" /d "%~dp0backend" cmd /k uv run uvicorn app.main:app --reload --reload-dir app --port 8000
) else (
  echo       La API ya estaba corriendo.
)
if "%HAS_NPM%"=="1" (
  call :start_front
  if errorlevel 1 goto :fail
)

call :wait_for "%API_URL%/api/health" API
if "%HAS_NPM%"=="1" call :wait_for "%FRONT_URL%" Front

echo [6/6] Abriendo el navegador...
if "%HAS_NPM%"=="1" start "" "%FRONT_URL%"
start "" "%API_URL%/docs"
start "" "%MAILPIT_URL%"

echo.
echo == EdiFlow esta corriendo ==
echo    Front:   %FRONT_URL%
echo    Swagger: %API_URL%/docs
echo    Mailpit: %MAILPIT_URL%
echo    La API y el front corren en las ventanas "EdiFlow API" y "EdiFlow Front".
echo    Para apagar: detener.bat
if not defined EDIFLOW_NO_PAUSE pause
exit /b 0

:start_front
curl.exe -sf --max-time 2 -o nul "%FRONT_URL%"
if not errorlevel 1 (
  echo       El front ya estaba corriendo.
  exit /b 0
)
if not exist "frontend\node_modules" (
  echo       Instalando dependencias del front, solo la primera vez...
  pushd frontend
  call npm install --silent
  if errorlevel 1 (
    popd
    echo.
    echo [ERROR] Fallo npm install en frontend. Mira el mensaje de arriba.
    exit /b 1
  )
  popd
)
start "EdiFlow Front" /d "%~dp0frontend" cmd /k npm run dev -- --port 5173 --strictPort
exit /b 0

:wait_for
rem Espera hasta 60 segundos a que la URL responda.
for /l %%i in (1,1,60) do (
  curl.exe -sf --max-time 2 -o nul "%~1" && (
    echo       %~2 listo.
    exit /b 0
  )
  ping -n 2 127.0.0.1 >nul
)
echo       [AVISO] %~2 no respondio a tiempo. Mira su ventana.
exit /b 0

:fail_migrate
popd
echo.
echo [ERROR] Fallaron las dependencias, las migraciones o el seed. Mira el mensaje de arriba.

:fail
echo.
if not defined EDIFLOW_NO_PAUSE pause
exit /b 1