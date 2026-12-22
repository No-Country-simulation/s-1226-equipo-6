# Usuarios

> Tarjeta: DOC-02 · Estado: borrador para revisar

EdiFlow tiene **tres roles**. Cada persona ve solo la información de **su edificio** y, en el caso de residentes, de **su unidad**.

---

## Administración

| | |
|---|---|
| **Quién es** | La persona que gestiona el edificio. Hay **1 admin por edificio**. |
| **Qué hace** | Ve todo lo que pasa en el edificio, carga unidades y residentes, gestiona solicitudes de mantenimiento, revisa reservas y consulta el historial. |
| **Dispositivo** | Principalmente **computadora**. A veces el celular para revisar alertas. |
| **Cuánto la usa** | Todos los días, en sesiones de 15 a 60 minutos. |
| **Qué necesita ver primero** | Alertas (paquetes sin retirar, solicitudes atrasadas, reservas del día) y KPIs del edificio. |
| **Tono** | **Profesional y claro.** Puede tener más detalle y datos. |
| **Qué le duele hoy** | No tener trazabilidad y enterarse tarde de los problemas. |

## Recepción

| | |
|---|---|
| **Quién es** | Portería o recepción del edificio. Puede haber varias personas por turno. |
| **Qué hace** | Registra paquetes y los entrega, recibe visitas, valida el QR y registra el ingreso. |
| **Dispositivo** | **PC de mostrador o celular.** Muchas veces con una mano ocupada o con gente esperando. |
| **Cuánto la usa** | Todo el turno, muchas veces por hora, en acciones de pocos segundos. |
| **Qué necesita ver primero** | Las acciones rápidas: "Registrar paquete", "Entregar", "Escanear QR". |
| **Tono** | **Breve y directo.** Botones grandes, pocos campos, mensajes de una línea. |
| **Qué le duele hoy** | Tener que llamar o buscar al residente por cada paquete o visita. |

## Residente

| | |
|---|---|
| **Quién es** | Persona que vive en una unidad: propietaria, inquilina o familiar (`owner`, `tenant`, `family`). Una persona puede estar en más de una unidad. |
| **Qué hace** | Recibe avisos de paquetes, autoriza visitas (genera el QR), reserva espacios comunes y crea solicitudes de mantenimiento. |
| **Dispositivo** | **Celular**, casi siempre. |
| **Cuánto la usa** | Algunas veces por semana, cuando le llega un aviso o necesita algo. |
| **Qué necesita ver primero** | Sus avisos pendientes y sus próximas reservas y visitas. |
| **Tono** | **Amable y cercano**, sin jerga técnica. |
| **Qué le duele hoy** | No enterarse de sus paquetes y no saber en qué estado está su pedido de arreglo. |

---

TODO(Gerald): validar con Pamela si falta algún escenario de uso por rol (por ejemplo, recepción con varios turnos en el mismo día).
