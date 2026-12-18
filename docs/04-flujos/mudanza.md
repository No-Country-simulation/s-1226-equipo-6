# Flujo de Mudanzas (`reservations` con `type=move` + `move_checklist_items`)

Máquina de estados para solicitudes de mudanza (ingreso, egreso o cambio de unidad). En el modelo de datos, una mudanza es una **reserva especializada** (`type="move"`) que **siempre requiere aprobación de administración** y lleva un **checklist operativo**.

- **Casos de uso relacionados:** `CU-MUD-01` *(prioridad "si sobra tiempo", `BE-16`)*
- **Decisiones aplicadas:**
  - **D-07 (Aceptada):** requiere **14 días de anticipación**, **aprobación obligatoria** de administración y **checklist base**.
  - **D-14 (Negada):** el mecanismo técnico para tareas programadas (`released`) queda pendiente de definición; se documenta como `system (tarea programada)`.

## Diagrama de estados

```mermaid
stateDiagram-v2
    [*] --> pending: request_move
    pending --> approved: approve
    pending --> rejected: reject
    pending --> cancelled: cancel
    approved --> confirmed: confirm
    approved --> cancelled: cancel
    approved --> released: release_auto
    confirmed --> completed: complete_with_checklist
    confirmed --> cancelled: cancel
    completed --> [*]
    rejected --> [*]
    cancelled --> [*]
    released --> [*]
```

## Tabla de transiciones

| Estado origen | Acción | Estado destino | Rol que puede | Notifica a | Qué se escribe en `activity_log` |
|---|---|---|---|---|---|
| `[*]` | `request_move` (solicitar mudanza con `type="move"`) | `pending` | `resident`, `admin` | Administración (in-app + email) y Residente (constancia de solicitud) | `action="move.requested"`, `entity_type="reservation"`, `from_status=null`, `to_status="pending"`, `actor_id`, `unit_id`, `building_id`, `metadata={type:"move", move_kind, start_at, end_at}` |
| `pending` | `approve` (aprobar mudanza y habilitar checklist) | `approved` | `admin` | Residente (in-app + email) y Recepción (in-app: mudanza programada) | `action="move.approved"`, `from_status="pending"`, `to_status="approved"`, `actor_id` |
| `pending` | `reject` (rechazar mudanza) | `rejected` | `admin` | Residente de la unidad (in-app + email) | `action="move.rejected"`, `from_status="pending"`, `to_status="rejected"`, `actor_id`, `metadata={reason}` |
| `approved` | `confirm` (confirmar fecha y logística previa) | `confirmed` | `resident` *(titular)*, `admin` | Recepción y Administración (in-app) | `action="move.confirmed"`, `from_status="approved"`, `to_status="confirmed"`, `actor_id` |
| `pending` | `cancel` (cancelar solicitud pendiente) | `cancelled` | `resident` *(titular)*, `admin` | Administración (si cancela residente) o Residente (si cancela admin) | `action="move.cancelled"`, `from_status="pending"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `approved` | `cancel` (cancelar mudanza aprobada) | `cancelled` | `resident` *(titular)*, `admin` | Administración y Recepción (si cancela residente) o Residente (si cancela admin) | `action="move.cancelled"`, `from_status="approved"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `confirmed` | `cancel` (cancelar mudanza confirmada) | `cancelled` | `resident` *(titular)*, `admin` | Administración y Recepción (in-app + email) o Residente (si cancela admin) | `action="move.cancelled"`, `from_status="confirmed"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `approved` | `release_auto` *(automática: sin confirmación previa)* | `released` | `system` *(tarea programada)* | Residente y Administración (in-app + email) | `action="move.released"`, `from_status="approved"`, `to_status="released"`, `actor_id="system"`, `metadata={reason:"unconfirmed_before_deadline"}` |
| `confirmed` | `complete_with_checklist` (cerrar mudanza verificada) | `completed` | `reception`, `admin` | Residente y Administración (in-app) | `action="move.completed"`, `from_status="confirmed"`, `to_status="completed"`, `actor_id`, `metadata={checklist_completed:true}` |

## Checklist base de mudanza (`move_checklist_items`)

Al crearse o aprobarse una mudanza, se generan los ítems base en `move_checklist_items` (marcados por `admin` o `reception` antes de completar):

- [ ] Reserva de ascensor de servicio y protección de cabina verificada.
- [ ] Datos del transporte / empresa de mudanza registrados en recepción.
- [ ] Horario permitido del edificio validado.
- [ ] Inspección de espacios comunes sin daños al finalizar.

Cada cambio de ítem del checklist registra trazabilidad (`checked_by`, `checked_at`) y escribe en `activity_log` (`action="move.checklist_item_updated"`).

## Transiciones automáticas

- **`approved` → `released`:** se ejecuta automáticamente **24 horas antes** de `start_at` si el residente no confirmó la mudanza (hereda la regla de confirmación previa de reservas, D-06).
- A diferencia de una reserva estándar, `confirmed` → `completed` es **manual** (lo realiza `reception` o `admin`) para validar que el checklist de mudanza quedó completo.

## Reglas de validación (Backend y QA)

- **Aprobación obligatoria:** una mudanza (`type="move"`) **nunca** puede crearse directamente en `approved`; siempre arranca en `pending` (D-07).
- **Anticipación mínima:** `start_at` debe estar al menos **14 días** en el futuro respecto a la fecha de solicitud (D-07); caso contrario devuelve `422 Unprocessable Entity` (`MOVE_MIN_NOTICE_NOT_MET`).
- **Cierre con checklist:** intentar ejecutar `complete_with_checklist` con ítems obligatorios pendientes devuelve `409 Conflict` (`MOVE_CHECKLIST_INCOMPLETE`).
- **Sin superposición:** no se permiten dos mudanzas activas (`pending`, `approved`, `confirmed`) en la misma franja horaria dentro del mismo edificio (`409 Conflict`, `RESERVATION_OVERLAP`).
- **Estados terminales:** `completed`, `rejected`, `cancelled` y `released` no admiten nuevas transiciones (`409 Conflict`).
- **Aislamiento:** intentar acceder o operar sobre una mudanza de otro edificio devuelve `404 Not Found`.
