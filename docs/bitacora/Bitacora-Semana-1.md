# Bitácora — Semana 1

Registro de avances, decisiones, pendientes y bloqueos correspondientes a la primera semana de trabajo.

------------

## Lunes 2026-12-07

* **Fecha:** 2026-12-07 (10:00 AM)
* **Asistentes:** Pamela, Juanpi, Pablo

### Qué se hizo
* Lectura del documento *EdiFlow Contexto* en Drive para analizar el alcance del proyecto y sumar ideas (por ejemplo, empezar con 1 edificio y luego expandir a distintos condominios/edificios).
* Se propuso organizar el equipo en 2 grupos (mañana y tarde/noche), con Juan como intermediario en ambos y comunicación continua por Discord o WhatsApp.
* Se revisaron los 7 puntos de definición inicial (edificio vs. condominio, alcance multi-edificio, visitas/QR, reglas de reserva, mudanzas, notificaciones y país/idioma/UTC).
* Se creó el repositorio en GitHub: `https://github.com/No-Country-simulation/s-1226-equipo-6.git`.

### Decisiones (preliminares)
* **Tipo de propiedad:** Enfocar la primera versión únicamente en edificios (no casas ni lotes por tiempos), dejando un campo `tipo` genérico para futuras expansiones.
* **Alcance multi-edificio:** Propuesta de manejar 1 administrador por edificio *(a revisar si un administrador puede gestionar varios edificios)*.
* **Visitas y QR:** Generar un QR mensual para visitas del inquilino con aviso previo (se vence cada mes y se actualiza con el pago de cuota). En recepción pedir datos mínimos: Nombre, DNI, Teléfono y a quién viene a ver. Si llega sin QR, consultar al inquilino antes de autorizar el ingreso y registrar los datos.
* **Alcance v1:** Limitar la primera versión a un solo país y al idioma español (más adelante sumar inglés y otros países).

### Pendientes
* Definir y confirmar las herramientas y el lenguaje a utilizar en el proyecto (Python/Django vs. Java/Spring Boot).
* Profundizar las definiciones de reglas de reserva, mudanzas, notificaciones y alcance multi-edificio.

### Bloqueos
* **Estado:** Incompleto (pendiente de definir herramientas y lenguajes).

------------

## Jueves 2026-12-10

* **Fecha:** 2026-12-10 (18:00)
* **Asistentes:** Jhohan, Juanpi, Gerald, Luis

### Qué se hizo
* Organización del equipo por áreas:
  * **Frontend:** Gerald, Guillermina, Jhoan
  * **Backend y BDD:** Juan, Pablo, Pedro, Héctor, Luis
  * **QA:** Pamela
  * **A definir:** Benja
* Se conversó sobre el stack tecnológico a utilizar.

### Decisiones
* Se planteó utilizar el stack: **Python, React, PostgreSQL, FastAPI, SQLAlchemy (ORM) y Docker**.

### Pendientes
* Definir el área asignada a Benja.

### Bloqueos
* Ninguno reportado.

------------

## Viernes 2026-12-11

* **Fecha:** 2026-12-11 (19:30)
* **Asistentes:** JuanPi, Pablo, Julieta

### Qué se hizo
* Desarrollo de las tarjetas del GitHub Projects.

### Decisiones
* Ninguna registrada.

### Pendientes
* Iniciar las tareas planificadas en GitHub Projects.

### Bloqueos
* Ninguno reportado.