# Flujo de Paquetes (`packages`)

Máquina de estados para la recepción, notificación, entrega y devolución de paquetes y correspondencia.

- **Casos de uso relacionados:** `CU-PAQ-01` a `CU-PAQ-04`
- **Módulo:** Paquetes (módulo piloto, `BE-08`)
- **Regla de borrado:** nunca se borran registros físicamente; todo cierre ocurre por cambio de estado (`delivered` o `returned`).

## Diagrama de estados

```mermaid
stateDiagram-v2
    [*] --> received: register
    received --> notified: notify
    received --> delivered: deliver
    received --> returned: return
    notified --> delivered: deliver
    notified --> returned: return
    delivered --> [*]
    returned --> [*]
```

## Tabla de transiciones

| Estado origen | Acción | Estado destino | Rol que puede | Notifica a | Qué se escribe en `activity_log` |
|---|---|---|---|---|---|
| `[*]` | `register` (registrar paquete) | `received` | `reception`, `admin` | Residente de la unidad *(dispara transición a `notified` si el aviso se envía al registrar)* | `action="package.registered"`, `entity_type="package"`, `from_status=null`, `to_status="received"`, `actor_id`, `unit_id`, `building_id`, `metadata={carrier, description}` |
| `received` | `notify` (enviar aviso al residente) | `notified` | `system` *(automática al registrar)*, `reception`, `admin` | Residente de la unidad (in-app + email según `BE-09`) | `action="package.notified"`, `from_status="received"`, `to_status="notified"`, `actor_id` *(o `system`)* |
| `received` | `deliver` (entrega directa en portería) | `delivered` | `reception`, `admin` | Residente de la unidad (in-app) | `action="package.delivered"`, `from_status="received"`, `to_status="delivered"`, `actor_id`, `metadata={picked_up_by, delivered_at}` |
| `notified` | `deliver` (marcar como entregado) | `delivered` | `reception`, `admin` | Residente de la unidad (in-app) | `action="package.delivered"`, `from_status="notified"`, `to_status="delivered"`, `actor_id`, `metadata={picked_up_by, delivered_at}` |
| `received` | `return` (devolver al remitente) | `returned` | `reception`, `admin` | Residente de la unidad (in-app + email) | `action="package.returned"`, `from_status="received"`, `to_status="returned"`, `actor_id`, `metadata={reason}` |
| `notified` | `return` (devolver al remitente) | `returned` | `reception`, `admin` | Residente de la unidad (in-app + email) | `action="package.returned"`, `from_status="notified"`, `to_status="returned"`, `actor_id`, `metadata={reason}` |

## Transiciones automáticas

- **`received` → `notified`:** ocurre automáticamente al crear el paquete cuando se encola o envía la notificación al residente (`BE-09`). Si el residente retira el paquete en el acto antes de notificarse, recepción puede pasar directo de `received` a `delivered`.
- **Alertas sin cambio de estado (`CU-PAQ-04`):** un proceso periódico puede alertar a administración o al residente cuando un paquete lleva varios días en `notified`, sin alterar su estado.

## Reglas de validación (Backend y QA)

- **Estados terminales:** `delivered` y `returned` no admiten ninguna transición posterior.
- **Entrega duplicada:** intentar ejecutar `deliver` sobre un paquete en `delivered` o `returned` devuelve `409 Conflict` (`PACKAGE_ALREADY_DELIVERED` / `INVALID_STATE_TRANSITION`).
- **Datos obligatorios al entregar:** registrar `picked_up_by` (quién retiró el paquete) y `delivered_at` (UTC ISO 8601).
- **Permisos:** un `resident` solo puede consultar los paquetes de su unidad; cualquier intento de cambiar estado devuelve `403 Forbidden`.
- **Aislamiento:** intentar acceder o operar sobre un paquete de otro edificio devuelve `404 Not Found`.
