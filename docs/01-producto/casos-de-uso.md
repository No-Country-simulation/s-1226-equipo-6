# Casos de uso

> Tarjeta: DOC-02 · Estado: borrador para revisar
> Formato: **"Como [rol] quiero [acción] para [beneficio]"**. Cada caso tiene un ID para que QA (QA-04) y UX (UX-02) lo puedan referenciar.
> Los estados exactos de cada flujo los define DOC-04 en `docs/05-flujos/`. Acá se describe **qué** quiere cada rol, no **cómo** se programa.

---

## Paquetes (módulo piloto)

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-PAQ-01 | Como **recepción** quiero **registrar un paquete en menos de 10 segundos** para que el residente se entere sin que yo lo llame. | MVP |
| CU-PAQ-02 | Como **residente** quiero **recibir un aviso (in-app y por email) cuando llega un paquete** para retirarlo sin tener que preguntar. | MVP |
| CU-PAQ-03 | Como **recepción** quiero **marcar un paquete como entregado y registrar quién lo retiró** para que quede constancia si hay un reclamo. | MVP |
| CU-PAQ-04 | Como **administración** quiero **ver los paquetes que llevan varios días sin retirar** para avisar al residente o liberar espacio. | MVP |

**Reglas que ya sabemos:** un paquete entregado no se puede volver a entregar (409). Nada se borra: se cambia el estado.

## Visitas con QR

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-VIS-01 | Como **residente** quiero **autorizar una visita y generar un QR** para que mi invitado entre sin que recepción me tenga que llamar. | MVP |
| CU-VIS-02 | Como **recepción** quiero **escanear el QR de la visita con el celular** para validar en segundos que está autorizada. | MVP |
| CU-VIS-03 | Como **recepción** quiero **registrar una visita que llega sin QR y pedirle autorización al residente** para no dejar entrar a nadie sin permiso. | MVP |
| CU-VIS-04 | Como **residente** quiero **recibir un aviso cuando mi visita ingresa** para saber que ya llegó. | MVP |

**Reglas que ya sabemos:** el QR es por visita, de un solo uso y con vencimiento (D-05). Un QR vencido o ya usado se rechaza. Los datos personales del visitante se guardan por un tiempo limitado (D-08).

## Solicitudes (incidentes y mantenimiento)

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-SOL-01 | Como **residente** quiero **crear una solicitud de mantenimiento con una descripción** para que la administración se entere del problema. | MVP |
| CU-SOL-02 | Como **residente** quiero **ver en qué estado está mi solicitud** para no tener que preguntar cada día. | MVP |
| CU-SOL-03 | Como **administración** quiero **cambiar el estado de una solicitud y dejar un comentario** para que el residente sepa qué se está haciendo. | MVP |
| CU-SOL-04 | Como **recepción** quiero **reportar un incidente en un espacio común** para que la administración lo resuelva. | MVP |
| CU-SOL-05 | Como **residente** quiero **adjuntar una foto a la solicitud** para mostrar mejor el problema. | Si sobra tiempo (BE-17) |

## Reservas de espacios comunes

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-RES-01 | Como **residente** quiero **ver qué horarios están libres en el SUM** para elegir uno que me sirva. | MVP |
| CU-RES-02 | Como **residente** quiero **reservar un espacio común sin que se superponga con otra reserva** para tener la seguridad de que va a estar disponible. | MVP |
| CU-RES-03 | Como **residente** quiero **confirmar o cancelar mi reserva** para liberar el espacio si no lo voy a usar. | MVP |
| CU-RES-04 | Como **administración** quiero **configurar las reglas de cada espacio** (duración máxima, anticipación) para adaptarlas a cada edificio. | MVP |

**Reglas que ya sabemos (D-06, propuesta):** máximo de hs por reservas acordar, anticipación entre 48 h y 60 días, sin aprobación, confirmar 48 h antes y liberar 24 h antes. Las fechas se calculan con la zona horaria del edificio.

## Ficha de unidad (criterio de éxito)

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-FIC-01 | Como **administración** quiero **ver en una sola pantalla todo lo que pasa en una unidad** (residentes, paquetes, visitas, solicitudes, reservas e historial) para entender su situación sin buscar en varios lados. | MVP |
| CU-FIC-02 | Como **residente** quiero **ver la ficha de mi unidad** para tener todo lo mío en un solo lugar. | MVP |
| CU-FIC-03 | Como **recepción** quiero **buscar una unidad y ver quién vive ahí** para saber a quién avisar o entregar. | MVP |

---

## Módulos de soporte

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-DSH-01 | Como **cualquier rol** quiero **ver un dashboard con mis alertas y acciones rápidas** para saber qué tengo que hacer apenas entro. | MVP |
| CU-NOT-01 | Como **residente** quiero **recibir las notificaciones importantes también por email** para enterarme aunque no abra la app. | MVP |
| CU-ACT-01 | Como **administración** quiero **ver el registro de actividad** (quién hizo qué y cuándo) para resolver reclamos con datos. | MVP |
| CU-ADM-01 | Como **administración** quiero **cargar el edificio, las unidades y los residentes** (desde SQLAdmin) para empezar a usar la app. | MVP |
| CU-MUD-01 | Como **residente** quiero **pedir una mudanza con 14 días de anticipación** para que la administración la apruebe y coordine. | Si sobra tiempo (BE-16) |
| CU-EXP-01 | Como **administración** quiero **exportar listados a CSV** para trabajarlos en una planilla. | Si sobra tiempo (BE-17) |

---

TODO(Pamela): revisar que cada caso tenga al menos un caso de prueba en QA-04 (camino feliz + rol sin permiso + otro edificio).
