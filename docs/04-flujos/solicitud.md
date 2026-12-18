# Flujo de Solicitudes (`service_requests`)

Máquina de estados para incidentes y solicitudes de mantenimiento reportados por residentes, recepción o administración.

- **Casos de uso relacionados:** `CU-SOL-01` a `CU-SOL-05`
- **Clasificación obligatoria de cada solicitud:**
  - **Tipo (`type`):** `incident` | `maintenance`
  - **Prioridad (`priority`):** `low` | `medium` | `high` | `urgent`

## Diagrama de estados

```mermaid
stateDiagram-v2
    [*] --> open: create
    open --> in_progress: start_work
    open --> cancelled: cancel
    in_progress --> resolved: resolve
    in_progress --> cancelled: cancel
    resolved --> closed: close
    resolved --> in_progress: reopen
    closed --> [*]
    cancelled --> [*]
```

## Tabla de transiciones

| Estado origen | Acción | Estado destino | Rol que puede | Notifica a | Qué se escribe en `activity_log` |
|---|---|---|---|---|---|
| `[*]` | `create` (crear solicitud o incidente) | `open` | `resident`, `reception`, `admin` | Administración (in-app; si `priority="urgent"`, también email) | `action="request.created"`, `entity_type="service_request"`, `from_status=null`, `to_status="open"`, `actor_id`, `unit_id` *(nullable si es espacio común)*, `building_id`, `metadata={type, priority}` |
| `open` | `start_work` (asignar responsable / tomar solicitud) | `in_progress` | `admin` | Creador de la solicitud / Residente de la unidad (in-app) | `action="request.started"`, `from_status="open"`, `to_status="in_progress"`, `actor_id`, `metadata={assigned_to}` |
| `in_progress` | `resolve` (marcar como resuelta) | `resolved` | `admin` | Creador de la solicitud / Residente de la unidad (in-app + email) | `action="request.resolved"`, `from_status="in_progress"`, `to_status="resolved"`, `actor_id`, `metadata={resolution_note}` |
| `resolved` | `close` (confirmar conformidad y cerrar) | `closed` | `resident` *(creador)*, `admin`, `system` *(automática tras plazo de conformidad)* | Administración (si cierra el residente) o Residente (si cierra admin/sistema) | `action="request.closed"`, `from_status="resolved"`, `to_status="closed"`, `actor_id` *(o `system`)* |
| `resolved` | `reopen` (indicar que el problema persiste) | `in_progress` | `resident` *(creador)*, `admin` | Administración (in-app) | `action="request.reopened"`, `from_status="resolved"`, `to_status="in_progress"`, `actor_id`, `metadata={reason}` |
| `open` | `cancel` (cancelar solicitud abierta) | `cancelled` | `resident` *(creador)*, `reception` *(si la creó)*, `admin` | Administración (si cancela residente/recepción) o Creador (si cancela admin) | `action="request.cancelled"`, `from_status="open"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `in_progress` | `cancel` (cancelar solicitud en curso) | `cancelled` | `admin` | Creador de la solicitud / Residente de la unidad (in-app + email) | `action="request.cancelled"`, `from_status="in_progress"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |

## Transiciones automáticas

- **`resolved` → `closed` (opcional / automática):** si una solicitud permanece en `resolved` durante un plazo de cortesía (por ejemplo, 7 días) sin que el residente la reabra ni la cierre manualmente, una tarea programada (`system`) puede cerrarla automáticamente. El mecanismo de ejecución programada queda pendiente según **D-14**.

## Reglas de validación (Backend y QA)

- **Estados terminales:** `closed` y `cancelled` no admiten nuevas transiciones (`409 Conflict`, `INVALID_STATE_TRANSITION`).
- **Valores válidos:** `type` solo acepta `incident` o `maintenance`; `priority` solo acepta `low`, `medium`, `high` o `urgent` (`422 Unprocessable Entity` si se envía otro valor).
- **Comentarios:** los comentarios en `service_request_comments` se permiten mientras la solicitud no esté en estado terminal (`closed` o `cancelled`).
- **Permisos:** un `resident` solo puede ver, cancelar (en `open`), reabrir o cerrar solicitudes de su unidad; solo `admin` puede pasar a `in_progress` o `resolved` (`403 Forbidden`).
- **Aislamiento:** intentar operar sobre una solicitud de otro edificio devuelve `404 Not Found`.
