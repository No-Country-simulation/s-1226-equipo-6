# Alcance de la versión del Demo Day

> Tarjeta: DOC-02 · Estado: borrador para revisar
> Fuente: prompt de contexto (`docs/00-contexto/prompt-ia.md`). Si cambia el alcance, se actualizan **los dos** archivos en el mismo PR.

El objetivo es un MVP de **1 edificio, completo y estable**, que funcione el día de la demo (cierre: 08/01/2027, congelamiento de código: 07/01).

## Entra (MVP)

- **Paquetes:** registrar → notificar → entregar (módulo piloto).
- **Visitas con QR** y flujo de recepción.
- **Solicitudes:** incidentes y mantenimiento.
- **Reservas de espacios comunes**, sin superposición.
- **Ficha de unidad.**
- **Dashboards por rol:** KPIs, alertas y acciones rápidas.
- **Notificaciones** in-app y por email.
- **Registro de actividad.**
- **Carga de edificios, unidades y residentes** por SQLAdmin.
- **Datos de demo** con Faker.
- **Retención de datos personales** de visitantes.

## Si sobra tiempo

- **Mudanzas** con aprobación y checklist (BE-16).
- **Exportar a CSV** y **adjuntar fotos** a solicitudes (BE-17).

## Fuera de alcance

- Monedas, impuestos y pagos (expensas, cobros, facturación).
- Cualquier funcionalidad que no esté en las dos listas de arriba. **Si aparece una idea nueva, se anota y se discute; no se construye.**

## Lo que no se recorta nunca

**Visitas con QR, paquetes, reservas y ficha de unidad.** Son el corazón de la demo.

## Recortes si nos atrasamos (en este orden)

1. FE-10: solo el dashboard de administración.
2. BE-14: solo la franja de alertas.
3. BE-15 pasa a "si sobra tiempo".
4. FE-07: los estados se cambian desde SQLAdmin.
