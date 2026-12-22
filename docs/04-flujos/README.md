# 04 - Flujos y máquinas de estado

Definición formal de los estados, transiciones, permisos, notificaciones y registros en `activity_log` de los cinco flujos operativos de **EdiFlow**. Ningún flujo se implementa sin sus estados documentados aquí.

## Índice de flujos

| Flujo | Archivo | Estados principales | Transiciones automáticas |
|---|---|---|---|
| Paquetes | [paquete.md](paquete.md) | `received` → `notified` → `delivered` · `returned` | `received` → `notified` (al despachar aviso) |
| Visitas | [visita.md](visita.md) | `pre_authorized` / `pending_resident_ok` → `checked_in` → `checked_out` · `rejected`, `cancelled`, `expired` | `expired` (24 h QR / timeout de aprobación) |
| Solicitudes | [solicitud.md](solicitud.md) | `open` → `in_progress` → `resolved` → `closed` · `cancelled` | `resolved` → `closed` *(opcional por plazo de cortesía)* |
| Reservas | [reserva.md](reserva.md) | `pending` → `approved` → `confirmed` → `completed` · `rejected`, `cancelled`, `released` | `released` (24 h antes sin confirmar) · `completed` (fin de horario) |
| Mudanzas | [mudanza.md](mudanza.md) | `pending` → `approved` → `confirmed` → `completed` · `rejected`, `cancelled`, `released` *(+ checklist)* | `released` (24 h antes sin confirmar) |

## Convenciones transversales

- **Códigos de estado en inglés:** los estados se guardan como `varchar` en inglés (`CHECK` en PostgreSQL) y sus etiquetas visibles salen de los archivos de traducción (`i18n`), permitiendo soportar múltiples países e idiomas (D-02).
- **Cero borrado físico:** ningún flujo elimina registros; todo cierre o anulación se expresa mediante un estado terminal (`delivered`, `returned`, `checked_out`, `closed`, `completed`, `rejected`, `cancelled`, `expired`, `released`).
- **Trazabilidad obligatoria:** toda transición escribe un registro en `activity_log` con `building_id`, `entity_type`, `entity_id`, `action`, `from_status`, `to_status` y `actor_id` (o `"system"` en transiciones automáticas).
- **Códigos HTTP estándar:**
  - `409 Conflict`: transición de estado inválida o superposición de horarios.
  - `403 Forbidden`: el rol autenticado no tiene permiso para ejecutar esa transición.
  - `404 Not Found`: el recurso no existe o pertenece a otro edificio.
- **Tareas programadas:** las transiciones marcadas como `system` *(tarea programada)* requieren un scheduler o proceso periódico cuyo mecanismo técnico queda pendiente de definición según [D-14](../Decisiones.md#d-14-tareas-programadas-con-comandos-cli--cron-del-hosting).
