--docker/init-db.sql - Script de inicializacion de PostgreSQL

-- Cuando se ejecuta:
--   Docker lo monta en /docker-entrypoint-initdb.d/ (ver docker-compose.yml).
--   Postgres ejecuta los scripts de esa carpeta SOLO LA PRIMERA VEZ que
--   arranca, es decir, cuando el volumen de datos esta vacio.
--   Si lo modificas despues, no se vuelve a correr solo. Para forzarlo:
--       docker compose down -v   (borra los datos)
--       docker compose up -d     (arranca de cero y ejecuta este script)
--
-- Que bases existen al final:
--   ediflow       -> la crea Postgres automaticamente porque en el compose
--                    pusimos POSTGRES_DB: ediflow. Es la base de desarrollo.
--   ediflow_test  -> la creamos aca. La usan los tests (pytest) para no
--                    ensuciar ni borrar los datos de la base de desarrollo.
--
-- Por que NO ponemos "CREATE DATABASE ediflow;":
--   Esa base ya existe en este punto. El comando fallaria con
--   "database already exists" y cortaria toda la inicializacion.

-- Extension necesaria para los constraints EXCLUDE USING gist de reservations
-- (evitar superposicion de reservas y mudanzas; ver docs/03-modelo-datos.md).
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- El OWNER es el mismo usuario que usa la app, asi tiene permisos
-- completos para crear y borrar tablas durante los tests.
CREATE DATABASE ediflow_test OWNER ediflow;

-- Habilitar la misma extension en la base de tests.
\c ediflow_test
CREATE EXTENSION IF NOT EXISTS btree_gist;
