# Flujo de Visitas (`visits` y `visit_passes`)

Máquina de estados para el ingreso y egreso de visitantes, tanto preautorizados con QR como registrados en portería sin QR.

- **Casos de uso relacionados:** `CU-VIS-01` a `CU-VIS-04`
- **Decisiones aplicadas:**
  - **D-05 (Aceptada):** QR por visita, de un solo uso y con vencimiento de **24 horas** (token almacenado como hash).
  - **D-08 (Aceptada):** retención de datos personales de visitantes por **180 días**, configurable por edificio y país.
  - **D-14 (Negada):** el mecanismo técnico para tareas programadas (vencimientos) queda pendiente de definición; se documenta como `system (tarea programada)`.

## Diagrama de estados

```mermaid
stateDiagram-v2
    [*] --> pre_authorized: pre_authorize_qr
    [*] --> pending_resident_ok: register_without_qr

    pre_authorized --> checked_in: check_in_qr
    pre_authorized --> cancelled: cancel
    pre_authorized --> expired: expire_auto

    pending_resident_ok --> checked_in: approve_and_check_in
    pending_resident_ok --> rejected: reject
    pending_resident_ok --> cancelled: cancel
    pending_resident_ok --> expired: expire_auto

    checked_in --> checked_out: check_out

    checked_out --> [*]
    rejected --> [*]
    cancelled --> [*]
    expired --> [*]
```

## Tabla de transiciones

| Estado origen | Acción | Estado destino | Rol que puede | Notifica a | Qué se escribe en `activity_log` |
|---|---|---|---|---|---|
| `[*]` | `pre_authorize_qr` (autorizar visita y generar QR) | `pre_authorized` | `resident`, `admin` | Ninguno *(devuelve el QR al residente para compartir)* | `action="visit.pre_authorized"`, `entity_type="visit"`, `from_status=null`, `to_status="pre_authorized"`, `actor_id`, `unit_id`, `building_id`, `metadata={expires_at}` |
| `[*]` | `register_without_qr` (registrar visita sin QR en portería) | `pending_resident_ok` | `reception`, `admin` | Residente de la unidad (in-app + email solicitando autorización) | `action="visit.registered_without_qr"`, `from_status=null`, `to_status="pending_resident_ok"`, `actor_id`, `unit_id`, `building_id`, `metadata={visitor_name}` |
| `pre_authorized` | `check_in_qr` (escanear QR válido y registrar ingreso) | `checked_in` | `reception`, `admin` | Residente de la unidad (in-app: aviso de ingreso) | `action="visit.checked_in"`, `from_status="pre_authorized"`, `to_status="checked_in"`, `actor_id`, `metadata={method:"qr", checked_in_at}` |
| `pending_resident_ok` | `approve_and_check_in` (residente aprueba y recepción registra ingreso) | `checked_in` | `resident` *(aprueba)* + `reception` / `admin` *(registra ingreso)* | Recepción (al aprobar) y Residente (al ingresar) | `action="visit.checked_in"`, `from_status="pending_resident_ok"`, `to_status="checked_in"`, `actor_id`, `metadata={method:"manual_approval", approved_by, checked_in_at}` |
| `pending_resident_ok` | `reject` (rechazar ingreso) | `rejected` | `resident`, `reception`, `admin` | Recepción (si rechaza el residente) o Residente (si rechaza recepción/admin) | `action="visit.rejected"`, `from_status="pending_resident_ok"`, `to_status="rejected"`, `actor_id`, `metadata={reason}` |
| `pre_authorized` | `cancel` (revocar QR antes del ingreso) | `cancelled` | `resident` *(titular de la unidad)*, `admin` | Ninguno *(invalida el QR inmediatamente)* | `action="visit.cancelled"`, `from_status="pre_authorized"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `pending_resident_ok` | `cancel` (cancelar solicitud en espera) | `cancelled` | `reception`, `admin` | Residente de la unidad (in-app) | `action="visit.cancelled"`, `from_status="pending_resident_ok"`, `to_status="cancelled"`, `actor_id`, `metadata={reason}` |
| `pre_authorized` | `expire_auto` *(automática)* | `expired` | `system` *(tarea programada)* | Ninguno | `action="visit.expired"`, `from_status="pre_authorized"`, `to_status="expired"`, `actor_id="system"`, `metadata={reason:"qr_ttl_24h"}` |
| `pending_resident_ok` | `expire_auto` *(automática)* | `expired` | `system` *(tarea programada)* | Recepción y Residente (in-app) | `action="visit.expired"`, `from_status="pending_resident_ok"`, `to_status="expired"`, `actor_id="system"`, `metadata={reason:"approval_timeout"}` |
| `checked_in` | `check_out` (registrar egreso) | `checked_out` | `reception`, `admin` | Ninguno *(opcional: in-app al residente)* | `action="visit.checked_out"`, `from_status="checked_in"`, `to_status="checked_out"`, `actor_id`, `metadata={checked_out_at}` |

## Transiciones automáticas

- **`pre_authorized` → `expired`:** se ejecuta automáticamente al cumplirse las **24 horas** desde la emisión del QR sin haber sido utilizado (D-05). Además, el endpoint de escaneo debe validar `expires_at` en tiempo real y rechazar el QR incluso si el job todavía no corrió.
- **`pending_resident_ok` → `expired`:** se ejecuta automáticamente si el residente no responde dentro del tiempo límite configurado para autorizaciones en portería (por ejemplo, 30 minutos).
- **Depuración de datos personales (D-08):** una tarea programada anonimiza o purga los datos personales del visitante al cumplirse 180 días (configurable por edificio y país) sin eliminar el registro de auditoría.

## Reglas de validación (Backend y QA)

- **QR de un solo uso:** al pasar a `checked_in`, el pase QR queda marcado como usado. Reintentar escanear un QR ya usado, cancelado o vencido devuelve `409 Conflict` (`VISIT_PASS_ALREADY_USED`, `VISIT_PASS_EXPIRED` o `VISIT_CANCELLED`).
- **Estados terminales:** `checked_out`, `rejected`, `cancelled` y `expired` no admiten nuevas transiciones.
- **Permisos:** `reception` no puede preautorizar visitas con QR por cuenta de un residente; `resident` no puede hacer `check_in` ni `check_out` (`403 Forbidden`).
- **Aislamiento:** cualquier operación sobre una visita de otro edificio devuelve `404 Not Found`.
