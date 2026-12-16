# Contexto Analizado — EdiFlow

## Grupo

| Integrante | Rol | Dedicación diaria |
| :--- | :--- | :--- |
| Héctor Armando Cortez | Backend | Medio Tiempo |
| Pamela Calafate | QA | Medio Tiempo |
| Juan Alvarez | Backend y BDD | Tiempo Completo |
| Pedro Vallejos | Backend | Medio Tiempo |
| Pablo Domingo Ruiz Diaz | Backend y BDD | Medio Tiempo |
| Geraldin Nuñez Vasquez | UX/UI & Front | Medio Tiempo |
| Guillermina | Front | Medio Tiempo |
| Luis Angel Calegari | Backend | Medio Tiempo |
| Jhohan E. Mambru Buten | Full Stack | Medio Tiempo |
| Benjamin Quinteros Tacconi | Full Stack | Tiempo Completo |

## Proyecto Analizado

EdiFlow es una web multiedificio que reemplaza WhatsApp, planillas y el cuaderno de portería. El corazón no son los módulos, es una pantalla: la **ficha de unidad**. Elegís un edificio o una unidad y ves residentes, accesos, paquetes, reservas, mudanzas e incidentes, con el historial de quién hizo qué. Ese es el criterio de éxito del enunciado, así que todo el diseño se hace para llegar ahí.

### Usuarios y tono

* **Administración:** ve y gestiona todo, y necesita datos. Tono informativo y con números.
* **Recepción:** usa la app todo el día, con apuro, así que tiene que ser rápida. Pocas palabras, botones grandes, cero texto de relleno.
* **Residente (inquilino):** usa la app poco y desde el celular, así que tiene que ser simple. Tono amable y sin jerga (*"Tu paquete llegó a recepción"*, no *"Delivery registrado"*).

> Quien evalúa el Demo Day mira si el flujo completo se entiende en 3 minutos.  
> **Tono general:** profesional, calmo y claro.  
> **Botones:** siempre con verbos (*"Autorizar visita"*, *"Marcar entregado"*).

Ediflow es el WhatsApp + planilla + cuaderno de portería, pero ordenado en un solo sistema. Un **edificio** tiene **unidades** (deptos), y cada unidad tiene **residentes**. Todo lo que pasa (visita, paquete, reserva, reclamo) se guarda atado a **una unidad y una persona**. Cada cambio queda anotado: **quién, cuándo y qué hizo**. Nada se borra, todo cambia de estado.

## Qué hay que construir

### Base transversal (sin esto nada funciona)

* Login, roles y multiedificio.
* Registro de actividad (la trazabilidad).
* Notificaciones.

### 4 módulos operativos

El enunciado lista 8, pero comparten lógica y por eso se agrupan en 4:

1. **Visitas + QR + pantalla de recepción.**
2. **Paquetes y correspondencia.**
3. **Reservas** (espacios comunes, y mudanzas como un tipo de reserva con aprobación).
4. **Solicitudes** (incidentes y mantenimiento como tipos de la misma entidad).

### Prioridad y alcance

* **Prioridad:** auth/roles → edificios/unidades/residentes → visitas+QR → paquetes → solicitudes → reservas → ficha de unidad.
* **Si da el tiempo:** mudanzas con checklist, emails, exportar CSV, adjuntar fotos.
* **Por ahora no va:** app nativa, WhatsApp API, pagos/expensas, hardware de acceso real, microservicios.

## Stack y decisiones técnicas

**Propuesta:** Le pedí a la IA que me tirara posibles opciones de stack que podríamos usar y me tiró esto:

| Pieza | Python | Java |
| :--- | :--- | :--- |
| **Framework** (la base de todo) | **Django** | **Spring Boot** (con Maven) |
| **Base de datos** | PostgreSQL | PostgreSQL |
| **Acceso a la DB** (escribís clases, no SQL a mano) | ORM de Django | Spring Data JPA (Hibernate) |
| **Migraciones** (cambios de tablas versionados) | Vienen en Django, se generan casi solas | Flyway (scripts SQL a mano) |
| **Login y roles** | Incluido en Django (usuarios, grupos, permisos) | Spring Security (más configuración) |
| **Pantallas** | Plantillas HTML de Django | Thymeleaf |
| **Panel de administración** | **Gratis** (Django Admin) | No existe, hay que construirlo |
| **Generar QR** | librería `qrcode` | librería `ZXing` |
| **Emails** | incluido en Django | Spring Mail |
| **Tareas programadas** (QR vencidos) | comando + cron | `@Scheduled` (incluido) |
| **Pruebas** | `pytest-django` | JUnit 5 + Spring Boot Test |
| **Datos de demo** | Faker | Datafaker |

### Lo que no cambia con ninguno de los dos (navegador)

* **Bootstrap** (o Tailwind) para que se vea bien y sea responsive.
* **html5-qrcode** para que recepción escanee con la cámara.
* **FullCalendar** para el calendario de reservas y **Chart.js** para los gráficos (los dos se cargan con una línea en el HTML, sin instalar nada).

### Qué hace cada cosa, en simple

* **Framework:** el "kit de construcción". Ya trae resuelto lo repetitivo (rutas, login, conexión a la DB) para que programes solo las reglas de Ediflow.
* **ORM:** escribís `Paquete`, `Unidad`, `Visita` como clases y él arma las tablas y las consultas. Vos te ocupás de la lógica.

### Python o Java

*(Charla para ver si incorporamos React)*

**Para este proyecto elegiría Python + Django**, con una condición.

**Por qué Django:**
* Trae login, roles, migraciones, ORM, emails y panel de administración en un solo paquete. Con Spring Boot tendrías que armar casi todo eso.
* El panel de admin te da gratis el alta y edición de edificios, unidades y residentes. Es mucho trabajo menos.
* La restricción que evita reservas que se pisan se escribe **directo en el modelo** (`ExclusionConstraint`). En Java va en un script SQL aparte.

### Criterio de elección del stack

* **La condición:** si la mayoría del equipo ya sabe Java y Spring Boot, vayan con Java. Spring Security es conocido por ser difícil de configurar para juniors, pero un equipo que ya lo usó va a ir más rápido que uno que aprende Django desde cero.
* Encuesta rápida: *"¿quién ya usó Django, quién ya usó Spring Boot?"*. Si hay empate, **Django**.
* **No usar FastAPI:** es más liviano, pero tendrían que armar a mano el login, los roles, las migraciones y el panel de admin.

### Stack mínimo para arrancar (semanas 1–3)

* **Python:** Python 3.12+, Django, PostgreSQL, Bootstrap, Git/GitHub.
* **Java:** Java 21, Spring Boot (Web, Data JPA, Security, Thymeleaf), Maven, PostgreSQL, Flyway, Bootstrap, Git/GitHub.

> Para que todos tengan la misma base de datos, PostgreSQL se levanta con un solo comando usando **Docker**, o lo instalan directo si prefieren.

## Reglas del equipo

1. Cada tabla lleva `building_id`, y un usuario **nunca** ve datos de otro edificio ni de otra unidad que no sea suya.
2. Cada cambio de estado escribe una línea en `activity_log`.
3. Cada flujo tiene sus estados definidos por escrito antes de programarlo.
4. Se trabaja por rama y PR, nunca directo a `main`.
5. Nada de claves en el repo (`.env` ignorado, `.env.example` sin valores reales).

## Referencias de diseño (inspiración)

* Menú lateral + tarjetas de números arriba + paneles abajo.
* Acciones rápidas (*"Check-in visitante"*, *"Nuevo ticket"*, *"Publicar aviso"*), ideales para recepción.
* Franja de alertas (*"1 ticket urgente, 6 incidentes abiertos"*), armada con una consulta simple (sin IA).