# Registro de Decisiones de Arquitectura y Producto (ADR) — D-01 a D-17

> **Fecha:** 2026-12-16
> **Quiénes decidieron:** Por completar
> **Tarjeta:** DEF-01

---

## Resumen de estado

| ID | Título | Estado |
|---|---|---|
| D-01 | Fecha de cierre y freeze de código | Aceptada |
| D-02 | Multi-país, i18n y exclusión de monedas/impuestos/pagos | Aceptada |
| D-03 | Tabla `organizations` y 1 administrador por edificio | Aceptada |
| D-04 | Relación residente ↔ unidad mediante `unit_residents` | Aceptada |
| D-05 | QR por visita, de un solo uso y con vencimiento de 24 hs | Aceptada |
| D-06 | Reglas de reserva de espacios comunes | Provisoria |
| D-07 | Reglas de mudanzas | Aceptada |
| D-08 | Retención de datos personales de visitantes | Aceptada |
| D-09 | Fecha de fin de contrato (`lease_end_date`) | Provisoria |
| D-10 | Documento de identidad genérico y catálogo por país | Aceptada |
| D-11 | Rol de Benja en el equipo | Aceptada |
| D-12 | Estrategia de hosting para la demo | Aceptada |
| D-13 | Librería de componentes y estilos del Frontend (`shadcn/ui` + Tailwind) | Provisoria (Negada) |
| D-14 | Tareas programadas con CLI + cron del hosting | Negada |
| D-15 | Idioma del código y de la interfaz (UI) | Negada |
| D-16 | Gestor de dependencias de Python (`uv`) | Aceptada |
| D-17 | Generación de cliente API desde OpenAPI (Orval) | Aceptada |

---

## D-01: Fecha de cierre y freeze de código

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** El equipo cuenta con un calendario acotado para llegar al Demo Day de No Country con un MVP estable, probado por QA y sin cambios de último momento que rompan la demo.
- **Opciones:**
  1. Seguir desarrollando hasta el mismo 08/01/2027 sin congelamiento previo.
  2. Congelar el código el 07/01/2027 con validación de QA-03 y dejar el 08/01/2027 como margen de cierre.
- **Decisión:** Se acepta cerrar el **08/01/2027** (posible Demo Day) y congelar el código el **07/01/2027**, sujeto a la aprobación de **QA-03**.
- **Consecuencias:** Todo feature que no esté listo antes del 07/01/2027 queda fuera del MVP o sujeto a los recortes definidos; el 08/01/2027 se reserva exclusivamente para ajustes críticos o preparación de la demo.

---

## D-02: Multi-país, `i18n` y exclusión de monedas, impuestos y pagos

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Aunque el MVP se demuestra con un solo edificio, el diseño busca permitir escalar a múltiples países (inicialmente Argentina y Perú) sin rehacer la base de datos. Al mismo tiempo, incorporar pagos, monedas e impuestos implicaría integraciones con pasarelas, reglas fiscales por país y flujos financieros complejos que pondrían en riesgo la entrega en 4 semanas.
- **Opciones:**
  1. Modelar solo para un país fijo y agregar pagos en el MVP.
  2. Soportar `country_code`, `locale` y `timezone` por edificio junto con el catálogo de países (BE-18) e `i18n`, dejando monedas, impuestos y pagos fuera de alcance.
- **Decisión:** Se acepta configurar país, `locale` y zona horaria por edificio más el catálogo de países (AR y PE) e `i18n`, dejando **monedas, impuestos y pagos fuera de alcance** del MVP.
- **Consecuencias:** Se simplifica drásticamente el alcance funcional y de seguridad del MVP, a la vez que la base de datos queda preparada para operar en distintos países y zonas horarias sin migraciones destructivas a futuro.

---

## D-03: Tabla `organizations` y 1 administrador por edificio

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** En el futuro, una misma empresa administradora podría gestionar varios edificios bajo una misma cuenta, aunque en el MVP actual cada edificio funciona de manera independiente con un único administrador.
- **Opciones:**
  1. Omitir la tabla `organizations` y vincular todo directamente a `building_id`.
  2. Crear la tabla `organizations` con una sola fila inicial y mantener 1 administrador por edificio.
- **Decisión:** Se mantiene la tabla `organizations` con **1 sola fila** por ahora y **1 administrador por edificio**.
- **Consecuencias:** No agrega complejidad a la interfaz ni a los permisos del MVP, pero deja lista la estructura multi-organización para escalar más adelante.

---

## D-04: Relación residente ↔ unidad mediante `unit_residents`

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** En un edificio, una misma unidad puede tener un propietario, inquilinos y familiares viviendo en ella, y una misma persona podría estar vinculada a más de una unidad. Poner `unit_id` directo en la tabla de usuarios limitaría esta realidad.
- **Opciones:**
  1. Agregar una columna `unit_id` directa en la tabla `users`.
  2. Usar una tabla intermedia `unit_residents` con el tipo de vínculo (`owner`, `tenant`, `family`).
- **Decisión:** La relación entre residentes y unidades se modela mediante la tabla **`unit_residents`** (`owner`, `tenant` o `family`), nunca con `unit_id` en el usuario.
- **Consecuencias:** Permite representar múltiples residentes por unidad y distinguir roles dentro del departamento; las consultas de residente deben pasar por `unit_residents`.

---

## D-05: QR por visita, de un solo uso y con vencimiento de 24 hs

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** El ingreso de visitantes con QR es uno de los módulos centrales de la demo y requiere trazabilidad real y seguridad frente a usos indebidos o códigos reutilizados.
- **Opciones:**
  1. QR permanente o mensual por visitante frecuente.
  2. QR generado por visita, de un solo uso y con vencimiento fijo de 24 horas (almacenando el token como hash).
- **Decisión:** Se implementa **QR por visita, de un solo uso y con vencimiento de 24 hs**, guardando el token como **hash** en la base de datos.
- **Consecuencias:** Mejora la seguridad y la trazabilidad de cada ingreso en recepción; requiere validar expiración y estado de uso al escanear el código.

---

## D-06: Reglas de reserva de espacios comunes

- **Estado:** Provisoria *(fecha de revisión: por definir)*
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Cada espacio común (SUM, parrilla, etc.) necesita reglas claras para evitar superposiciones y reservas fantasma, sin restringir de entrada la duración cuando el residente elige un bloque horario puntual.
- **Opciones:**
  1. Fijar una duración máxima de 4 horas para todas las reservas.
  2. No imponer duración máxima fija y definir el rango horario (`X` hs a `Y` hs) al momento de reservar, manteniendo el resto de las reglas configurables por defecto.
- **Decisión:** Queda de forma **provisoria** sin duración máxima fija (el horario de `'X' hs a 'Y' hs` se define al crear la reserva). El resto de los valores por defecto se mantienen: anticipación entre **48 h y 60 días**, **sin aprobación** previa, **confirmar 48 h antes** y **liberar 24 h antes**.
- **Consecuencias:** Brinda mayor flexibilidad al residente al reservar; deberá validarse en una próxima revisión si conviene agregar un tope horario para evitar bloqueos de todo el día.

---

## D-07: Reglas de mudanzas

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Las mudanzas impactan en ascensores, horarios permitidos y seguridad del edificio, por lo que requieren coordinación previa con la administración.
- **Opciones:**
  1. Permitir mudanzas sin aprobación previa o con menor anticipación.
  2. Exigir 14 días de anticipación, aprobación obligatoria de administración y checklist base.
- **Decisión:** Se acepta que las mudanzas requieran **14 días de anticipación**, siempre **con aprobación** y **checklist base** *(sujeto a prioridad "si sobra tiempo" en el alcance del MVP, tarjeta BE-16)*.
- **Consecuencias:** Estandariza el flujo de mudanzas si el equipo llega a implementarlo; no bloquea el camino crítico de la demo.

---

## D-08: Retención de datos personales de visitantes

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Al registrar documentos y datos de visitantes se debe cumplir con normativas de protección de datos personales (Ley 25.326 en Argentina y Ley 29733 en Perú) evitando almacenar información sensible indefinidamente.
- **Opciones:**
  1. Conservar los datos de visitantes sin plazo de vencimiento.
  2. Definir un plazo de retención de 180 días, configurable por edificio y país.
- **Decisión:** Se acepta una retención de **180 días**, configurable por edificio y país.
- **Consecuencias:** Cubre el cumplimiento normativo base y obliga a contemplar un mecanismo periódico de anonimización o depuración al cumplirse el plazo.

---

## D-09: Fecha de fin de contrato (`lease_end_date`)

- **Estado:** Provisoria *(fecha de revisión: por definir)*
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Se evaluó agregar la fecha de finalización de contrato en los vínculos de inquilinos (`unit_residents`), pero no aporta valor directo a los flujos centrales del MVP.
- **Opciones:**
  1. Incluir `lease_end_date` como campo opcional desde el inicio.
  2. Dejarlo fuera del alcance del MVP actual.
- **Decisión:** Queda en estado **Provisoria** y **fuera del alcance** del MVP por ahora.
- **Consecuencias:** Evita agregar campos y validaciones innecesarias en el formulario y en la base de datos durante las semanas críticas; si se necesita a futuro, se puede sumar como columna nullable.

---

## D-10: Documento de identidad genérico y catálogo por país

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Cada país maneja distintos tipos de identificación (DNI, CE, Pasaporte, etc.). Usar un campo rígido llamado `dni` acoplaría el sistema a un solo país.
- **Opciones:**
  1. Usar un campo único `dni`.
  2. Usar `id_document_type` + `id_document_number`, validando los tipos desde el catálogo de cada país (BE-18).
- **Decisión:** Se acepta modelar el documento de forma genérica (`id_document_type` + `id_document_number`) tomando los tipos válidos del catálogo del país.
- **Consecuencias:** Hace consistente el diseño multi-país junto con D-02 y requiere tener poblado el catálogo de países en BE-18.

---

## D-11: Rol de Benja en el equipo

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Era necesario formalizar la asignación de Benja dentro del tablero sin comprometer las tarjetas del camino crítico hacia el Demo Day.
- **Opciones:**
  1. Dejar su rol sin definir hasta más adelante.
  2. Confirmar su rol en Frontend + integración, sin tarjetas críticas asignadas.
- **Decisión:** Se acepta asignar a Benja en **Frontend + integración, sin tarjetas críticas**.
- **Consecuencias:** Da claridad sobre quién toma `DOC-03`, `FE-01`, `INF-02`, `INF-03` y `FE-08`, protegiendo la ruta crítica de entrega.

---

## D-12: Estrategia de hosting para la demo

- **Estado:** Aceptada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** La app necesita HTTPS obligatorio (para que funcione la cámara al escanear QR en dispositivos móviles) y una arquitectura simple de desplegar y mantener para la demo.
- **Opciones:**
  1. Desplegar frontend y backend en servicios y dominios separados, configurando CORS complejo y certificados distintos.
  2. Servir backend y frontend desde un mismo servicio y dominio con HTTPS + PostgreSQL administrado.
- **Decisión:** Se acepta desplegar en **un solo servicio (back + front en el mismo dominio con HTTPS) + PostgreSQL administrado**.
- **Consecuencias:** Reduce problemas de CORS, cookies y despliegue; simplifica la operación para OPS-01 y DEMO-01.

---

## D-13: Librería de componentes y estilos del Frontend (`shadcn/ui` + Tailwind)

- **Estado:** Provisoria (Negada / Aún no) *(fecha de revisión: por definir)*
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Se propuso estandarizar el frontend con `shadcn/ui` y Tailwind CSS, pero el equipo todavía no terminó de validar si es la mejor opción para todos los integrantes de front.
- **Opciones:**
  1. Aprobar `shadcn/ui` + Tailwind CSS de forma definitiva.
  2. Dejarla negada provisoriamente hasta definir la librería de UI con el equipo de frontend.
- **Decisión:** Queda **provisoriamente negada (aún no aprobada)** hasta nueva definición del equipo de frontend.
- **Consecuencias:** El equipo de frontend deberá cerrar qué librería de componentes/estilos utilizará antes de avanzar con las pantallas definitivas.

---

## D-14: Tareas programadas con comandos CLI + cron del hosting

- **Estado:** Negada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Existen tareas periódicas (como vencimiento de QR, recordatorios o retención de datos) que requieren un mecanismo de ejecución en segundo plano.
- **Opciones:**
  1. Implementar comandos CLI ejecutados por el cron del hosting.
  2. Descartar esa alternativa y definir otro mecanismo de ejecución.
- **Decisión:** **Negada.** No se implementará el esquema de comandos CLI + cron del hosting.
- **Consecuencias:** Queda pendiente definir y documentar qué alternativa técnica se utilizará en su reemplazo (por ejemplo, tareas en segundo plano de la aplicación u otro scheduler).

---

## D-15: Idioma del código y de la interfaz (UI)

- **Estado:** Negada
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Se había propuesto exigir todo el código en inglés y los textos visibles en español exclusivamente mediante archivos `i18n`.
- **Opciones:**
  1. Aprobar la regla estricta de código en inglés + UI en español vía `i18n`.
  2. Rechazar esa regla en su formulación actual.
- **Decisión:** **Negada.**
- **Consecuencias:** Deberá aclararse con el equipo qué convención de idioma se aplicará tanto en el código como en la interfaz de usuario para evitar inconsistencias entre módulos.

---

## D-16: Gestor de dependencias de Python (`uv`)

- **Estado:** Provisoria (Negada / Por ahora no) *(fecha de revisión: por definir)*
- **Fecha:** 2026-12-16
- **Quiénes decidieron:** Por completar
- **Contexto:** Se propuso utilizar `uv` como gestor de dependencias para el backend en Python, pero por el momento no se adopta.
- **Opciones:**
  1. Adoptar `uv` de forma obligatoria en el proyecto.
  2. No aprobar `uv` por ahora y evaluar o mantener otra herramienta estándar.
- **Decisión:** Queda **provisoriamente negada (por ahora no)**.
- **Consecuencias:** Queda por confirmar qué gestor de paquetes/entornos usará el equipo de backend (`pip` + `venv`, `poetry`, etc.) para unificar la guía de instalación local.

## D-17: Generación de cliente API desde OpenAPI (Orval)

- **Estado:** Aceptada
- **Fecha:** 2026-12-29
- **Quiénes decidieron:** Jhohan
- **Tarjeta:** FE-02

- **Contexto:** El frontend necesita consumir los endpoints del backend manteniendo sincronizados los tipos TypeScript con el contrato OpenAPI. La generación manual de tipos y hooks puede producir inconsistencias y trabajo repetitivo.

- **Opciones:**
  1. Utilizar `openapi-typescript` para generar los tipos y desarrollar manualmente las funciones de consumo de API.
  2. Utilizar `Orval` para generar tipos y hooks compatibles con TanStack Query desde el contrato OpenAPI.

- **Decisión:** Se adopta `Orval` para generar automáticamente los tipos y hooks de TanStack Query a partir de `/openapi.json`.

- **Consecuencias:** Se reduce el mantenimiento manual de tipos y hooks, se mejora la consistencia entre frontend y backend y se facilita la incorporación de nuevos endpoints. Será necesario configurar el generador, el cliente HTTP y documentar el procedimiento de regeneración.