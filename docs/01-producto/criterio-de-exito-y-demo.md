# Criterio de éxito y recorrido del Demo Day

> Tarjeta: DOC-02 · Estado: **primer borrador**. El guion final lo cierra DEMO-02.

## Criterio de éxito

La demo es un éxito si, al abrir la **ficha de una unidad**, se ve en **una sola pantalla** todo lo que pasó en ella durante el recorrido: sus residentes, el paquete recibido y entregado, la visita que ingresó con QR, la solicitud creada y la reserva hecha, cada una con su historial (quién, qué y cuándo).

Si eso funciona de punta a punta, sin errores y con datos reales del flujo (no cargados a mano), cumplimos el objetivo del MVP.

## Recorrido de 3 minutos (borrador)

**Preparación:** edificio de demo cargado con Faker. Tres sesiones abiertas: administración (compu), recepción (celular) y residente del 4°B (celular). URL de demo con HTTPS para que funcione la cámara.

| Tiempo | Rol | Qué se muestra | Caso de uso |
|---|---|---|---|
| 0:00 – 0:20 | — | El problema en una frase: "Hoy esto vive en un cuaderno y en WhatsApp". | — |
| 0:20 – 0:50 | Recepción | Llega un paquete para el 4°B. Se registra en segundos. | CU-PAQ-01 |
| 0:50 – 1:05 | Residente | Le llega el aviso al celular (in-app y email en Mailpit). | CU-PAQ-02 |
| 1:05 – 1:35 | Residente → Recepción | El residente autoriza una visita y comparte el QR. Recepción lo escanea y registra el ingreso. | CU-VIS-01, CU-VIS-02 |
| 1:35 – 1:55 | Residente | Reserva el SUM para el sábado. Se muestra que un horario ocupado no se puede elegir. | CU-RES-02 |
| 1:55 – 2:15 | Residente | Crea una solicitud: "Pierde agua la canilla del baño". | CU-SOL-01 |
| 2:15 – 2:45 | Administración | Ve el dashboard con las alertas y abre la **ficha del 4°B**: aparece todo lo anterior con su historial. | CU-DSH-01, CU-FIC-01 |
| 2:45 – 3:00 | — | Cierre: "Un solo lugar, con registro de todo. Listo para más edificios y países." | — |

**Plan B:** si falla la cámara, recepción ingresa el código del QR a mano. Si falla el email, se muestra solo la notificación in-app.

TODO(Gerald): definir quién presenta y con qué dispositivos, junto con DEMO-02.
