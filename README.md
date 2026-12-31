# EdiFlow

[![CI](https://github.com/No-Country-simulation/s-1226-equipo-6/actions/workflows/ci.yml/badge.svg)](https://github.com/No-Country-simulation/s-1226-equipo-6/actions/workflows/ci.yml)

Sistema integral de gestión de edificios y condominios. Es una web multiedificio que reemplaza WhatsApp, las planillas y el cuaderno de portería por un único sistema, con un registro trazable de cada solicitud: quién la hizo, quién la gestionó y qué acciones se realizaron.
 
> Proyecto del equipo 6 (No Country, simulación s-1226).
 
---
 
## Índice
 
- [El problema](#el-problema)
- [La solución](#la-solución)
- [Pantalla central: la ficha de unidad](#pantalla-central-la-ficha-de-unidad)
- [Usuarios y roles](#usuarios-y-roles)
- [Módulos](#módulos)
- [Alcance](#alcance)
- [Estado del proyecto](#estado-del-proyecto)
- [Stack tecnológico](#stack-tecnológico)
- [Estructura de la carpeta](#estructura-de-la-carpeta)
- [Cómo empezar](#cómo-empezar)
- [Reglas del equipo](#reglas-del-equipo)
- [Glosario](#glosario)
- [Equipo](#equipo)
 
---
 
## El problema
 
Hoy la operación de un edificio está repartida entre varios canales:
 
- Los pedidos de los residentes llegan por WhatsApp.
- Las visitas se anotan a mano en el cuaderno de portería.
- Las reservas de parrilla, salón o pileta se manejan con planillas.
- Los paquetes se registran sin un seguimiento claro.
- Los incidentes y mantenimientos no tienen responsable ni estado.
 
Como resultado, cuando alguien pregunta "¿qué pasó en esta unidad?", responder lleva tiempo y depende de qué tan bien se haya anotado cada cosa.
 
## La solución
 
EdiFlow centraliza todo en un solo lugar. Cada evento (una visita, un paquete, una reserva, un reclamo) queda atado a una **unidad** y a una **persona**, y cada cambio queda registrado. Nada se borra: las cosas cambian de estado.
 
La idea de fondo es el recorrido completo de un edificio:
 
```
Edificio → Unidad → Residente → Accesos → Paquetes → Reservas → Mudanzas → Incidentes → Mantenimiento → Notificaciones
```
 
## Pantalla central: la ficha de unidad
 
Es la pantalla más importante del sistema. El usuario elige un edificio o una unidad y ve, en un solo lugar:
 
- Residentes y propietarios.
- Visitas y autorizaciones de acceso.
- Paquetes y correspondencia.
- Reservas de espacios comunes.
- Mudanzas.
- Incidentes y solicitudes de mantenimiento.
- Historial de acciones: quién hizo qué y cuándo.
 
Si esta pantalla se entiende sin buscar en otros lados, el proyecto cumple su objetivo.
 
## Usuarios y roles
 
| Rol | Qué hace | Qué necesita de la app |
|---|---|---|
| **Administración** | Gestiona edificios, unidades y residentes | Ver todo y tener datos e indicadores |
| **Recepción** | Controla ingresos, visitas y paquetes | Rapidez, botones grandes, poco texto |
| **Residente** | Hace solicitudes, reservas y reportes | Simpleza, uso desde el celular |
 
Cada usuario ve solo los datos de su edificio y, cuando corresponde, de su unidad.
 
## Módulos
 
El proyecto tiene una base transversal y cuatro módulos operativos.
 
**Base transversal** (sin esto nada funciona):
- Login, roles y soporte multiedificio.
- Registro de actividad (trazabilidad).
- Notificaciones in-app y por email.
 
**Módulos operativos:**
 
1. **Visitas + QR + pantalla de recepción.** Autorizaciones de acceso y registro de ingreso y egreso.
2. **Paquetes y correspondencia.** Registro de recepción, aviso al residente y estado de la entrega.
3. **Reservas.** Espacios comunes con horario, anticipación y control de superposiciones. Las mudanzas se tratan como un tipo de reserva con aprobación.
4. **Solicitudes.** Incidentes y mantenimientos como tipos de una misma entidad, con responsable y estados.
 
## Alcance
 
**Prioridad de desarrollo:**
1. Auth y roles.
2. Edificios, unidades y residentes.
3. Visitas + QR.
4. Paquetes.
5. Solicitudes.
6. Reservas.
7. Ficha de unidad.
 
**Si el tiempo lo permite:** mudanzas con checklist, emails, exportación a CSV y adjuntar fotos.
 
**Fuera de alcance por ahora:** app nativa, integración con WhatsApp API, pagos y expensas, hardware de acceso real y microservicios.
 
**Primera versión:** un solo país y idioma español. Las fechas se guardan en UTC.
 
## Estado del proyecto
 
🟡 **En definición.** Ya están cerradas varias decisiones (alcance, idioma, fechas, tipo de propiedad y canales de notificación). Quedan pendientes:
 
- Elegir el stack (Python/Django o Java/Spring Boot).
- Definir el modelo de QR de visitas (un solo uso o mensual).
- Definir reglas de reservas (duración máxima, anticipación, aprobación).
- Definir los casos de mudanza (ingreso, salida y cambio de unidad).
- Escribir los estados de visitas, reservas y solicitudes antes de programarlos.
 
## Stack tecnológico
 
⚠️ **Pendiente de decisión.** El equipo evalúa dos opciones:
 
| Pieza | Opción A (Python) | Opción B (Java) |
|---|---|---|
| Framework | Django | Spring Boot |
| Base de datos | PostgreSQL | PostgreSQL |
| Migraciones | Incluidas en Django | Flyway |
| Login y roles | Incluido en Django | Spring Security |
| Pantallas | Plantillas de Django | Thymeleaf |
| Frontend | Bootstrap (o Tailwind) | Bootstrap (o Tailwind) |
 
Hasta que se decida, las instrucciones de ejecución de `backend/` y `frontend/` quedan sin completar.
 
## Estructura de la carpeta
 
```
s-1226-equipo-6/
├── backend/        # Lógica del servidor, base de datos y reglas de negocio
├── frontend/       # Pantallas que ve el usuario
├── docs/           # Documentación de diseño (estados, decisiones, glosario)
├── .env.example    # Variables de entorno de ejemplo (sin valores reales)
├── .gitignore      # Archivos que Git debe ignorar (incluye .env)
└── README.md       # Este archivo
```
 
Cada carpeta tiene su propio README con los detalles de qué contiene y cómo ejecutarla.
 
## Cómo empezar
 
Los pasos específicos de instalación y ejecución están en cada carpeta:
 
- **Backend:** ver [`backend/README.md`](./backend/README.md).
- **Frontend:** ver [`frontend/README.md`](./frontend/README.md).
 
Requisitos generales para todo el equipo:
 
- Git y acceso al repositorio.
- PostgreSQL, instalado directo o con Docker.
- Un archivo `.env` local copiado desde `.env.example`.
 
```bash
git clone https://github.com/No-Country-simulation/s-1226-equipo-6.git
cd s-1226-equipo-6
cp .env.example .env
```
### Forma rápida: `iniciar`

Con Docker Desktop abierto, levantá todo (base, mails, API y front) con un solo paso:

- **Windows:** doble clic en `iniciar.bat` (o `iniciar.bat seed` para cargar también los datos de demo).
- **Linux / Mac / Git Bash:** `./iniciar.sh` (o `./iniciar.sh seed`).

Se abre el navegador en el front, en Swagger y en Mailpit. Para apagar sin borrar datos: `detener.bat` o `./detener.sh`. Detalle en [`docs/guias/levantar-proyecto.md`](./docs/guias/levantar-proyecto.md#forma-rápida-iniciar-y-detener).


### Datos de demo (`make seed`)

Con la base levantada y migrada (`make up` y `make migrate`), puedes cargar los datos base de demostración (**1 organización**, edificio **Torre Palermo**, **40 unidades** 1A–10D, **1 admin**, **2 recepcionistas** y **60 residentes**):

```bash
make seed
```

El comando es **idempotente** (correrlo varias veces no duplica registros). Para borrar y recrear los datos en entorno local (`ENV=development`), ejecutar desde `backend/`:

```bash
uv run python -m app.seed --reset
```

Usuarios fijos de prueba (la contraseña de desarrollo está definida en `SEED_DEFAULT_PASSWORD` dentro de [`.env.example`](./.env.example)):

| Rol | Email | Unidad asignada |
|---|---|---|
| Administración | `admin@ediflow.dev` | — (edificio completo) |
| Recepción | `recepcion@ediflow.dev` | — (edificio completo) |
| Residente | `residente@ediflow.dev` | `1A` (titular) |
 
## Reglas del equipo
 
1. Cada tabla lleva `building_id`. Ningún usuario ve datos de otro edificio ni de una unidad que no le corresponde.
2. Cada cambio de estado escribe una línea en `activity_log`.
3. Cada flujo define sus estados por escrito antes de programarlo.
4. Se trabaja por rama y Pull Request. Nunca se sube código directo a `main`.
5. No se suben claves al repositorio. `.env` está ignorado y `.env.example` no tiene valores reales.
 
## Glosario
 
- **Edificio:** conjunto de unidades administrado por una administración.
- **Unidad:** departamento o espacio dentro del edificio. Tiene un campo "tipo" para futuras expansiones.
- **Residente:** persona que vive en la unidad.
- **Propietario:** dueño de la unidad. Puede o no ser residente.
- **Inquilino:** residente que alquila la unidad.
- **Visita:** persona que ingresa al edificio con autorización de un residente.
- **QR:** código de acceso que habilita una visita por un período determinado.
- **Activity log:** registro de todas las acciones realizadas en el sistema.
 
## Equipo
 
| Integrante | Rol |
|---|---|
| Héctor Armando Cortez | Backend |
| Pamela Calafate | QA |
| Juan Alvarez | Backend y BDD |
| Pedro Vallejos | Backend |
| Pablo Domingo Ruiz Diaz | Backend y BDD|
| Geraldin Nuñez Vasquez | UX/UI y Front |
| Guillermina | Front |
| Luis Angel Calegari | Backend |
| Jhohan E. Mambru Buten | Full Stack |
| Benjamín Quinteros Tacconi | Full Stack |
 
Reuniones: el equipo se divide en dos grupos (mañana y tarde/noche). Juan participa en ambos como intermediario. La comunicación diaria es por Discord o WhatsApp.
 
---
 
*Licencia: por definir.*
