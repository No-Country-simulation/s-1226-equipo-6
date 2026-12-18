# Flujo de Reservas de Espacios Comunes (`reservations`)

Máquina de estados para reservas de espacios comunes (SUM, parrilla, pileta, etc.) con control de superposiciones, confirmación previa y liberación automática.

- **Casos de uso relacionados:** `CU-RES-01` a `CU-RES-04`
- **Decisiones aplicadas:**
  - **D-06 (Provisoria):** sin duración máxima fija (el rango horario `start_at` → `end_at` se define al crear la reserva). Valores por defecto configurables por espacio: anticipación entre **48 h y 60 días**, **sin aprobación previa**, **confirmar 48 h antes** y **liberar 24 h antes**.
  - **D-14 (Negada):** el mecanismo técnico para tareas programadas (`released` / `completed`) queda pendiente de definición; se documenta como `system (tarea programada)`.

## Diagrama de estados

```mermaid
stateDiagram-v2
    [*] --> pending: create_requires_approval
    [*] --> approved: create_auto_approved

    pending --> approved: approve
    pending --> rejected: reject
    pending --> cancelled: cancel

    approved --> confirmed: confirm
    approved --> cancelled: cancel
    approved --> released: release_auto

    confirmed --> completed: complete_auto
    confirmed --> cancelled: cancel

    completed --> [*]
    rejected --> [*]
    cancelled --> [*]
    released --> [*]
```

## Tabla de transiciones

| Estado origen | Acción | Estado destino | Rol que puede | Notifica a | Qué se escribe en `activity_log` |
|---|---|---|---|---|---|
| `[*]` | `create_requires_approval` (espacio con `requires_approval=true`) | `pending` | `resident`, `admin` | Administración (in-app) y Residente (confirmación de solicitud recibida) | `action="reservation.created"`, `entity_type="reservation"`, `from_status=null`, `to_status="pending"`, `actor_id`, `unit_id`, `building_id`, `metadata={space_id, start_at, end_at}` |
| `[*]` | `create_auto_approved` (espacio con `requires_approval=false`, valor por defecto según D-06) | `approved` | `resident`, `admin` | Residente (in-app + email recordando confirmar 48 h antes) | `action="reservation.created"`, `entity_type="reservation"`, `from_status=null`, `to_status="approved"`, `actor_id`, `unit_id`, `building_id`, `metadata={space_id, start_at, end_at, auto_approved:true}` |
| `pending` | `approve` (aprobar reserva) | `approved` | `admin` | Residente de la unidad (in-app + email) | `action="reservation.approved"`, `from_status="pending"`, `to_status="approved"`, `actor_id` |
| `pending` | `reject` (rechazar reserva) | `rejected` | `admin` | Residente de la unidad (in-app + email) | `action="reservation.rejected"`, `from_status="pending"`, `to_status="rejected"`, `actor_id`, `metadata={reason}` |
| `approved` | `confirm` (confirmar asistencia dentro de la ventana previa) | `confirmed` | `resident` *(titular de la unidad)*, `admin` | Residente (confirmación in-app) y Recepción (aparece en agenda del día) | `action="reservation.confirmed"`, `from_status="approved"`, `to_status="confirmed"`, `actor_id` |
| `pending` | `cancel` (cancelar solicitud pendiente) | `cancelled` | `resident` *(titular)*, `admin` | Administración (si cancela residente) o Residente (si cancela admin) | `action="reservation.cancelled"`, `from_status="pending"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `approved` | `cancel` (cancelar reserva aprobada) | `cancelled` | `resident` *(titular)*, `admin` | Administración / Recepción (si cancela residente) o Residente (si cancela admin) | `action="reservation.cancelled"`, `from_status="approved"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `confirmed` | `cancel` (cancelar reserva confirmada) | `cancelled` | `resident` *(titular)*, `admin` | Recepción y Administración (si cancela residente) o Residente (si cancela admin) | `action="reservation.cancelled"`, `from_status="confirmed"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `approved` | `release_auto` *(automática: sin confirmación 24 h antes)* | `released` | `system` *(tarea programada)* | Residente de la unidad (in-app + email avisando que el horario fue liberado) | `action="reservation.released"`, `from_status="approved"`, `to_status="released"`, `actor_id="system"`, `metadata={reason:"unconfirmed_24h_before"}` |
| `confirmed` | `complete_auto` *(automática: finalizado `end_at`)* | `completed` | `system` *(tarea programada)*, `admin` | Ninguno | `action="reservation.completed"`, `from_status="confirmed"`, `to_status="completed"`, `actor_id` *(o `system`)* |

## Transiciones automáticas

- **`approved` → `released`:** se ejecuta automáticamente **24 horas antes** de `start_at` si el residente no confirmó la reserva (la ventana de confirmación se habilita 48 h antes según D-06). Al pasar a `released`, la franja horaria vuelve a quedar disponible para otros residentes.
- **`confirmed` → `completed`:** se ejecuta automáticamente una vez superada la fecha y hora de finalización (`end_at`, calculada en la zona horaria del edificio).

## Reglas de validación (Backend y QA)

- **Sin superposición:** no pueden coexistir dos reservas para el mismo `common_space_id` con rangos solapados en estados activos (`pending`, `approved`, `confirmed`). Un intento de solapamiento devuelve `409 Conflict` (`RESERVATION_OVERLAP`).
- **Ventana de anticipación:** `start_at` debe respetar la anticipación mínima y máxima configurada para el espacio (por defecto 48 h a 60 días); fuera de rango devuelve `422 Unprocessable Entity`.
- **Zona horaria:** las validaciones de anticipación y horarios permitidos se evalúan con la `timezone` del edificio; las fechas se persisten en UTC.
- **Estados terminales:** `completed`, `rejected`, `cancelled` y `released` no admiten nuevas transiciones (`409 Conflict`).
- **Permisos:** solo `admin` puede aprobar o rechazar; `reception` solo tiene acceso de lectura a la agenda del edificio (`403 Forbidden` si intenta modificar).
- **Aislamiento:** intentar acceder o operar sobre una reserva de otro edificio devuelve `404 Not Found`.
