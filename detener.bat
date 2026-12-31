@echo off
rem detener.bat - Apaga EdiFlow (INF-04). NO borra los datos de la base.
rem
rem Cierra las ventanas "EdiFlow API" y "EdiFlow Front" que abrio iniciar.bat y
rem apaga los contenedores (docker compose down, sin -v). Para borrar tambien
rem los datos: docker compose down -v

setlocal
cd /d "%~dp0"

echo == EdiFlow: deteniendo ==

taskkill /FI "WINDOWTITLE eq EdiFlow API*" /T /F >nul 2>nul && echo    API apagada.
taskkill /FI "WINDOWTITLE eq EdiFlow Front*" /T /F >nul 2>nul && echo    Front apagado.

docker info >nul 2>nul
if errorlevel 1 (
  echo    Docker no esta corriendo: no hay contenedores que apagar.
) else (
  docker compose down
)

echo == Listo. Los datos se conservan. Para volver a levantar: iniciar.bat ==
if not defined EDIFLOW_NO_PAUSE pause