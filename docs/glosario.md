# Glosario de EdiFlow

Equivalencias entre los términos del dominio en español y los nombres en inglés utilizados en el código y la base de datos.

> El código usa nombres en inglés y los textos visibles salen de archivos de traducción para facilitar la escalabilidad multi-país.

| Término (ES) | Nombre en código (EN) | Definición |
| :--- | :--- | :--- |
| Edificio | `Building` | Conjunto de unidades administrado por una administración. |
| Unidad | `Unit` | Departamento o espacio dentro del edificio (incluye un campo "tipo" para futuras expansiones). |
| Residente | `Resident` | Persona que vive en la unidad. |
| Paquete | `Package` | Paquete o correspondencia recibida para una unidad/residente. |
| Visita | `Visit` | Persona que ingresa al edificio con autorización de un residente. |
| Solicitud | `ServiceRequest` | Entidad que agrupa incidentes y solicitudes de mantenimiento con responsable y estados. |
| Reserva | `Reservation` | Reserva de un espacio común (las mudanzas se tratan como un tipo de reserva con aprobación). |
| Espacio común | `CommonSpace` | Espacios compartidos del edificio (salones, parrillas, coworking, canchas, etc.). |
| Registro de actividad | `ActivityLog` (`activity_log`) | Registro de todas las acciones y cambios de estado realizados en el sistema. |

## Otros términos de dominio

* **Propietario:** Dueño de la unidad. Puede o no ser residente.
* **Inquilino:** Residente que alquila la unidad.
* **QR:** Código de acceso que habilita una visita por un período determinado.
