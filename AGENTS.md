# AGENTS.md — Guía para agentes de IA en EdiFlow

Instrucciones base para cualquier agente de código que trabaje en este repositorio. Este archivo es un **mapa con reglas no negociables**; para contexto completo y decisiones detalladas, leer siempre las fuentes de verdad listadas abajo antes de editar.

## 1. Fuentes de verdad (leer antes de implementar)

| Tema | Archivo |
|---|---|
| Decisiones cerradas, provisorias y negadas (ADR) | [`docs/Decisiones.md`](docs/Decisiones.md) *(tiene prioridad si algún documento previo se contradice)* |
| Contexto general del proyecto y equipo | [`docs/00-contexto/prompt-ia.md`](docs/00-contexto/prompt-ia.md) |
| Flujo Git, commits, PRs y Definition of Done | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| Convenciones de API (`/api/v1`, errores, paginación, UTC) | [`docs/05-api.md`](docs/05-api.md) |
| Máquinas de estado de los 5 flujos operativos | [`docs/04-flujos/README.md`](docs/04-flujos/README.md) |
| Casos de uso y alcance del producto | [`docs/01-producto/casos-de-uso.md`](docs/01-producto/casos-de-uso.md) |
| Modelo de datos (cuando esté completo en `DOC-05`) | [`docs/03-modelo-datos.md`](docs/03-modelo-datos.md) |

## 2. Invariantes no negociables

1. **Aislamiento multiedificio:** toda tabla operativa lleva `building_id` y toda consulta filtra por el edificio del usuario autenticado. Si un recurso pertenece a otro edificio, responder **`404 Not Found`** (nunca `403`).
2. **Cero borrado físico:** nunca ejecutar `DELETE` sobre entidades operativas; todo cierre o anulación se expresa mediante cambio de `status` (`varchar` + `CHECK`) siguiendo [`docs/04-flujos/`](docs/04-flujos/README.md).
3. **Trazabilidad obligatoria:** toda transición de estado relevante registra un evento en `activity_log`.
4. **Relación residente ↔ unidad (`D-04`):** siempre mediante la tabla intermedia `unit_residents` (`owner`, `tenant`, `family`), nunca agregando `unit_id` en `users`.
5. **Diseño multi-país (`D-02`, `D-10`):**
   - Documentos genéricos con `id_document_type` + `id_document_number` (nunca un campo rígido `dni`).
   - Fechas almacenadas en **UTC** (`timestamptz`) e intercambiadas en **ISO 8601 con zona horaria**; "hoy" se calcula con la `timezone` del edificio.
   - Teléfonos en formato **E.164**; claves primarias **UUID**.
6. **Seguridad y control de versiones:** nunca incluir secretos, tokens ni archivos `.env` en el repositorio. Nunca hacer push directo a `main` ni a `dev`.

## 3. Decisiones negadas o abiertas (NO asumir ni instalar)

Verificar siempre [`docs/Decisiones.md`](docs/Decisiones.md) antes de introducir herramientas o patrones:

- **`D-13` (provisoriamente negada):** **no** instalar `shadcn/ui` ni asumir Tailwind hasta que el equipo de frontend cierre la librería de UI.
- **`D-14` (negada):** **no** implementar tareas programadas con comandos CLI + cron del hosting. Escribir la lógica periódica (vencimiento de QR, liberación de reservas, retención de visitantes `D-08`) como funciones de servicio reutilizables y testeables, desacopladas del scheduler.
- **`D-15` (negada):** la regla estricta de idioma código/UI está abierta. Seguir el idioma del módulo existente sin mezclar idiomas dentro de un mismo módulo; si el módulo es nuevo, preguntar antes de elegir.
- **`D-16` (provisoriamente negada):** **no** usar `uv` ni generar `uv.lock`; usar el gestor de dependencias que ya exista en `backend/` (o preguntar si aún no está definido).
- **Fuera de alcance del MVP:** monedas, impuestos y pagos (`D-02`), y `lease_end_date` en `unit_residents` (`D-09`).

## 4. Flujo Git y verificación

- **Ramas:** modelo Gitflow simplificado (`main` ← `dev` ← `tipo/ID-descripcion`). Las ramas de desarrollo salen de `dev` y se integran en `dev` mediante PR con al menos 1 aprobación; `dev` se promueve a `main` por PR.
- **Commits:** formato **Conventional Commits** (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
- **Base de datos:** máximo **1 migración de Alembic por PR**, revisando `upgrade()` y `downgrade()`.
- **Calidad (cuando exista código en `backend/`):** ejecutar `pytest`, `ruff` y `mypy` antes de pedir revisión.
- **Patrón de módulos:** una vez implementado el módulo piloto de Paquetes (`BE-08`), replicar su estructura sin inventar patrones paralelos.

## 5. Reglas de trabajo del agente

- Leer la tarjeta completa (objetivo, tareas técnicas, criterios de aceptación y dependencias) antes de modificar archivos.
- No inventar requisitos ni agregar librerías, carpetas o patrones nuevos sin avisar primero.
- Si algo contradice [`docs/Decisiones.md`](docs/Decisiones.md) o depende de una decisión abierta, detenerse y consultarlo.
- Mantener cambios acotados a una sola tarjeta por PR.
