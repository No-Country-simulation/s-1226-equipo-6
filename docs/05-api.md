# 05 - Convenciones de la API

Estándar de diseño para todos los endpoints de **EdiFlow**. Seguir estas reglas garantiza que backend y frontend puedan integrarse por contrato desde el primer día y que la API pueda evolucionar (por ejemplo, para una app móvil o nuevos países) sin romper clientes existentes.

## Resumen rápido

| Aspecto | Convención | Ejemplo |
|---|---|---|
| Prefijo y versión | `/api/v1` | `/api/v1/packages` |
| Nombres de recursos | Inglés, minúsculas, plural y `kebab-case` | `/api/v1/common-areas` |
| Formato de errores | JSON con `detail` y `code` | `{"detail": "...", "code": "PACKAGE_ALREADY_DELIVERED"}` |
| Paginación | Query params `limit` y `offset` | `?limit=20&offset=0` |
| Fechas y horas | ISO 8601 con zona horaria (UTC) | `2026-12-17T13:45:00Z` |
| Aislamiento / permisos / estado | `404` otro edificio · `403` rol sin permiso · `409` conflicto de estado | Ver tabla de códigos HTTP |

---

## Rutas y versionado

- Todas las rutas viven bajo el prefijo **`/api/v1`**. Versionar desde el inicio permite introducir cambios incompatibles en el futuro (`/api/v2`) sin afectar integraciones activas.
- Los recursos se nombran en **inglés y en plural**, usando sustantivos (no verbos en la URL base).
- Las acciones específicas sobre un recurso que representan una transición de estado se expresan como subrecurso en inglés con `POST`.

### Ejemplos de rutas

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/v1/packages` | Listar paquetes del edificio actual |
| `POST` | `/api/v1/packages` | Registrar un nuevo paquete |
| `GET` | `/api/v1/packages/{package_id}` | Obtener detalle de un paquete |
| `POST` | `/api/v1/packages/{package_id}/deliver` | Marcar un paquete como entregado |
| `GET` | `/api/v1/units/{unit_id}/residents` | Listar residentes de una unidad |
| `POST` | `/api/v1/reservations` | Crear una reserva de espacio común |
| `PATCH` | `/api/v1/requests/{request_id}` | Actualizar parcialmente una solicitud |

---

## Formato de respuestas y errores

Todas las respuestas usan `Content-Type: application/json` y nombres de campos en `snake_case` e inglés.

### Respuesta de error estándar

Todo error controlado devuelve exactamente esta estructura:

```json
{
  "detail": "El paquete ya fue entregado.",
  "code": "PACKAGE_ALREADY_DELIVERED"
}
```

- **`detail`**: mensaje legible para el usuario (en español, proveniente de los archivos de traducción/i18n del backend).
- **`code`**: identificador estable en `UPPER_SNAKE_CASE` e inglés para que el frontend pueda manejar casos específicos sin depender del texto.

#### Ejemplos de errores comunes

**Conflicto de estado (`409 Conflict`):**

```json
{
  "detail": "El paquete ya fue entregado.",
  "code": "PACKAGE_ALREADY_DELIVERED"
}
```

**Sin permiso por rol (`403 Forbidden`):**

```json
{
  "detail": "No tienes permisos para realizar esta acción.",
  "code": "FORBIDDEN_ROLE"
}
```

**Recurso inexistente o perteneciente a otro edificio (`404 Not Found`):**

```json
{
  "detail": "El recurso solicitado no existe.",
  "code": "RESOURCE_NOT_FOUND"
}
```

**Error de validación de campos (`422 Unprocessable Entity`):**

Cuando falla la validación del body o de los parámetros (por ejemplo, en FastAPI/Pydantic), el handler global debe normalizar la respuesta al mismo contrato estándar, agregando el campo opcional `errors` con el detalle por campo:

```json
{
  "detail": "Los datos enviados no son válidos.",
  "code": "VALIDATION_ERROR",
  "errors": [
    {
      "field": "unit_id",
      "message": "Debe ser un UUID válido."
    }
  ]
}
```

---

## Códigos de estado HTTP

| Código | Significado | Cuándo usarlo en EdiFlow |
|---|---|---|
| `200 OK` | Operación exitosa | Lecturas (`GET`), actualizaciones (`PATCH`/`PUT`) y acciones con cuerpo de respuesta |
| `201 Created` | Recurso creado | Altas exitosas (`POST`) |
| `204 No Content` | Exitoso sin cuerpo | Eliminaciones o acciones sin payload de respuesta |
| `400 Bad Request` | Solicitud mal formada | Parámetros de consulta inválidos o JSON mal formado |
| `401 Unauthorized` | No autenticado | Cookie de sesión ausente, token inválido o vencido, o usuario inactivo |
| `403 Forbidden` | Rol sin permiso | El usuario está autenticado, pero su rol no puede ejecutar la acción |
| `404 Not Found` | No encontrado / otro edificio | El recurso no existe **o pertenece a otro edificio** (no revelar existencia entre edificios) |
| `409 Conflict` | Conflicto de estado o regla | Transición de estado inválida (ej. entregar un paquete ya entregado) o superposición de reserva |
| `422 Unprocessable Entity` | Error de validación | Campos faltantes o con formato inválido en el body |
| `429 Too Many Requests` | Demasiados intentos | `TOO_MANY_ATTEMPTS`: 5 logins fallidos del mismo email + IP en 15 minutos. `TOO_MANY_REQUESTS`: más de 20 intentos de login por minuto desde la misma IP |

> **Regla de aislamiento multiedificio:** si un usuario intenta acceder a un recurso de otro edificio, la API responde **`404 Not Found`** (nunca `403`), para no confirmar la existencia de registros ajenos.

---

## Paginación

Los endpoints que devuelven colecciones aceptan los parámetros de consulta `limit` y `offset`:

- `limit`: cantidad máxima de elementos a devolver (valor por defecto recomendado: `20`, máximo: `100`).
- `offset`: cantidad de elementos a omitir desde el inicio (valor por defecto: `0`).

### Ejemplo de solicitud

```http
GET /api/v1/packages?limit=20&offset=0
Cookie: session=<jwt>
```

### Ejemplo de respuesta paginada

```json
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "building_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
      "unit_id": "6ba7b811-9dad-11d1-80b4-00c04fd430c8",
      "status": "received",
      "carrier": "Correo Argentino",
      "received_at": "2026-12-17T13:45:00Z",
      "delivered_at": null
    }
  ],
  "total": 42,
  "limit": 20,
  "offset": 0
}
```

---

## Fechas y zonas horarias

- Todas las fechas y timestamps en requests y responses se expresan en **ISO 8601 con zona horaria explícita**.
- En base de datos se almacenan en **UTC** (`Z` o `+00:00`).
- El frontend convierte a la zona horaria local del edificio o del usuario solo al mostrarlas en pantalla.

### Ejemplos válidos

- UTC: `2026-12-17T13:45:00Z`
- Con desplazamiento explícito: `2026-12-17T10:45:00-03:00`

### Ejemplo inválido (no usar)

- Sin zona horaria: `2026-12-17T13:45:00`

---

## Idioma y contratos

- **Endpoints, campos JSON, parámetros y códigos de error (`code`)**: siempre en **inglés**.
- **Mensajes de error (`detail`) y textos de negocio visibles**: en **español**, generados desde el sistema de traducción/i18n del backend.
- **Contrato primero:** al iniciar una tarjeta de backend, los schemas y endpoints con datos de ejemplo deben respetar estas convenciones desde el primer PR para que frontend pueda generar tipos y avanzar en paralelo.

---

## Registro de actividad (`activity_log`)

Toda transición de estado de los flujos de [`04-flujos/`](04-flujos/README.md) deja un evento en `activity_log`. La ficha de unidad se arma leyendo esta tabla.

---

## Autenticación y permisos

La sesión viaja **solo en una cookie** `session` (JWT HS256 que vence a las 8 h). El token nunca se devuelve en el body ni se guarda en `localStorage`.

| Atributo de la cookie | Valor |
|---|---|
| `HttpOnly` | Sí (JavaScript no la puede leer) |
| `SameSite` | `lax` |
| `Secure` | Solo cuando `ENV=production` |
| `Path` | `/` |
| `Max-Age` | `28800` (8 h) |

El frontend envía todas las solicitudes con `credentials: 'include'` y el header `X-Requested-With: ediflow` (ya lo hace `src/api/http.ts`).

### Protección CSRF

En `POST`, `PUT`, `PATCH` y `DELETE`, la API exige el header `X-Requested-With: ediflow`. Si falta o tiene otro valor, responde **403**:

```json
{"detail": "Falta el header de seguridad de la solicitud.", "code": "CSRF_HEADER_MISSING"}
```

### Endpoints

| Método | Ruta | Descripción | Respuestas |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Valida email y contraseña, setea la cookie y devuelve el usuario (`MeOut`) | `200`, `401 INVALID_CREDENTIALS`, `422`, `429 TOO_MANY_ATTEMPTS`, `429 TOO_MANY_REQUESTS` |
| `POST` | `/api/v1/auth/logout` | Borra la cookie. Funciona aunque no haya sesión | `204` |
| `GET` | `/api/v1/auth/me` | Usuario autenticado con rol, edificio, unidades y locale | `200`, `401 UNAUTHORIZED` |

- El login responde siempre el mismo **401** genérico (`"Email o contraseña incorrectos."`), sin decir si el email existe o si el usuario está inactivo.
- El email se compara sin espacios y en minúsculas.
- Bloqueo por intentos fallidos (SEC-01): con 5 fallos del mismo email desde la misma IP en 15 minutos, el siguiente intento recibe **429 `TOO_MANY_ATTEMPTS`** con header `Retry-After`, aunque la contraseña sea correcta. Se guarda en la tabla `login_attempts`. Un login correcto antes del bloqueo pone el contador en cero.
- Freno general por IP: más de 20 intentos por minuto desde la misma IP, con cualquier email, recibe **429 `TOO_MANY_REQUESTS`** con `Retry-After`. Es en memoria.
- Los límites se configuran con `LOGIN_MAX_FAILED_ATTEMPTS`, `LOGIN_LOCKOUT_MINUTES` y `LOGIN_IP_RATE_LIMIT_PER_MINUTE`. Detalle en [`guias/seguridad.md`](guias/seguridad.md).

```http
POST /api/v1/auth/login
Content-Type: application/json
X-Requested-With: ediflow

{"email": "residente@ediflow.dev", "password": "EdiFlow2026!"}
```

Respuesta de `login` y de `GET /api/v1/auth/me`:

```json
{
  "id": "9b2e4c1a-3f5d-4e6a-8b7c-1d2e3f4a5b6c",
  "email": "residente@ediflow.dev",
  "full_name": "Lucía Gómez",
  "role": "resident",
  "locale": "es-AR",
  "building": {
    "id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
    "name": "Torre EdiFlow",
    "country_code": "AR",
    "locale": "es-AR",
    "timezone": "America/Argentina/Buenos_Aires"
  },
  "units": [
    {"id": "6ba7b811-9dad-11d1-80b4-00c04fd430c8", "code": "4B", "floor": "4"}
  ]
}
```

- `locale` sale del edificio (D-02); los usuarios no tienen locale propio.
- `units` lista las unidades activas del residente (`unit_residents`). Para `admin` y `reception` es `[]`.

### Dependencias para los endpoints (`app/core/deps.py`)

| Dependencia | Qué hace | Si falla |
|---|---|---|
| `get_current_user` | Lee la cookie, valida el token y que el usuario siga `active` | `401` |
| `require_role(*roles)` | Deja pasar solo a los roles indicados. Único lugar donde se comparan roles | `403 FORBIDDEN_ROLE` |
| `get_current_building` | Devuelve el `building_id` del usuario. **Única fuente de `building_id`** para los services | `401` |
| `get_resident_unit_ids` | Unidades activas del residente para filtrar lo suyo (`[]` para staff) | `401` |

```python
from app.core.deps import get_current_building, require_role

@router.post("/packages", status_code=201)
def register_package(
    payload: PackageIn,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role("admin", "reception"))],
    building_id: Annotated[uuid.UUID, Depends(get_current_building)],
) -> PackageOut: ...
```

> **Regla:** ningún endpoint recibe `building_id` del cliente (ni en el body, ni en la URL, ni en query params). Siempre sale de `get_current_building`.

---

### Cómo se escribe: `log_activity()`

Los servicios llaman siempre a `app.shared.audit.log_activity()`. Nunca se inserta en `activity_log` a mano.

```python
package.status = "delivered"
log_activity(
    db,
    actor=current_user,          # None si la transición es automática (actor_type="system")
    building_id=package.building_id,
    entity_type="package",
    entity_id=package.id,
    action="package.delivered",
    unit_id=package.unit_id,
    from_status="notified",
    to_status="delivered",
    metadata={"picked_up_by": "titular"},
)
db.commit()  # lo hace el servicio, no log_activity()
```

- **No hace commit.** Usa la misma transacción que el cambio de estado: si uno falla, fallan los dos.
- **Solo inserción.** Las filas nunca se actualizan ni se borran. El modelo lo bloquea y tira `ActivityLogIsInsertOnly`.
- **`metadata`** guarda solo lo necesario de la transición (`reason`, `picked_up_by`, etc.). **Nunca** datos personales de visitantes (nombre, documento, teléfono): esta tabla no se anonimiza (D-08).
- Si el actor es de otro edificio que el recurso, `log_activity()` tira `ValueError`.

### Convención de `action`

Formato **`<entidad>.<verbo_en_pasado>`**, en inglés, minúsculas y `snake_case`. Los nombres exactos salen de la columna "Registro" de cada flujo en [`04-flujos/`](04-flujos/README.md).

| Flujo | `entity_type` | Ejemplos de `action` |
|---|---|---|
| Paquetes | `package` | `package.registered`, `package.notified`, `package.delivered`, `package.returned` |
| Visitas | `visit` | `visit.checked_in`, `visit.checked_out`, `visit.expired` |
| Visitantes (retención D-08) | `visitor` | `TODO(equipo)`: se define con la tarjeta de retención |
| Solicitudes | `service_request` | `request.resolved`, `request.closed` |
| Reservas | `reservation` | `reservation.confirmed`, `reservation.released` |
| Mudanzas | `reservation` | `move.completed`, `move.checklist_item_updated` |

`entity_type` solo acepta `package`, `visit`, `visitor`, `service_request` y `reservation` (`CHECK` en la base).

### `GET /api/v1/activity`

Lista los eventos **del edificio del usuario autenticado**, del más nuevo al más viejo:

- **`admin` y `reception`**: pueden consultar todos los eventos de su edificio y filtrar por cualquier unidad propia.
- **`resident`**: solo ve eventos de sus unidades activas (`unit_residents`). Si filtra por un `unit_id` de otro vecino del mismo edificio → **403**; si pertenece a otro edificio → **404**.

| Parámetro | Tipo | Descripción |
|---|---|---|
| `unit_id` | UUID, opcional | Solo eventos de esa unidad (ficha de unidad). Si la unidad es de otro edificio → **404**. |
| `entity_type` | opcional | `package`, `visit`, `visitor`, `service_request` o `reservation`. Otro valor → **422**. |
| `entity_id` | UUID, opcional | Historial de un recurso puntual (ej. un paquete). |
| `limit` | int, 1 a 100 | Por defecto `20`. |
| `offset` | int, ≥ 0 | Por defecto `0`. |

```http
GET /api/v1/activity?unit_id=6ba7b811-9dad-11d1-80b4-00c04fd430c8&limit=20&offset=0
```

```json
{
  "items": [
    {
      "id": "1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed",
      "building_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
      "unit_id": "6ba7b811-9dad-11d1-80b4-00c04fd430c8",
      "actor_type": "user",
      "actor_user_id": "9b2e4c1a-3f5d-4e6a-8b7c-1d2e3f4a5b6c",
      "entity_type": "package",
      "entity_id": "550e8400-e29b-41d4-a716-446655440000",
      "action": "package.delivered",
      "from_status": "notified",
      "to_status": "delivered",
      "metadata": {"picked_up_by": "titular"},
      "created_at": "2026-12-17T13:45:00Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```
> Requiere sesión (cookie `session`). Sin sesión responde **401**.

## Configuración del país (`GET /api/v1/meta/country`)

Devuelve la configuración del país **del edificio del usuario autenticado**, tomada del catálogo `COUNTRIES` (BE-18). El front la usa, por ejemplo, para el desplegable de tipo de documento y para mostrar el prefijo del teléfono.

```http
GET /api/v1/meta/country
```

```json
{
  "code": "AR",
  "name": "Argentina",
  "default_locale": "es-AR",
  "default_timezone": "America/Argentina/Buenos_Aires",
  "phone_prefix": "+54",
  "id_document_types": ["DNI", "PASSPORT"],
  "visitor_retention_days": 180
}
```

- Sin sesión responde **401**.
- No recibe parámetros: el país sale del edificio del usuario.

### Documento y teléfono según el país

Los schemas usan `IdDocumentType` y `PhoneE164` (`app/shared/validators.py`):

- `id_document_type` tiene que estar en `id_document_types` del país del edificio. Se guarda en mayúsculas.
- `phone` se recibe con prefijo (`+54 11 2233-4455`), tiene que ser un número válido de ese país y se guarda en E.164 (`+541122334455`).

Si no cumple, responde **422** con el formato estándar:

```json
{
  "detail": "Los datos enviados no son válidos.",
  "code": "VALIDATION_ERROR",
  "errors": [
    {
      "field": "id_document_type",
      "message": "Tipo de documento no válido para el país. Opciones: DNI, PASSPORT."
    }
  ]
}
```

Cómo sumar un país: [`guias/agregar-un-pais.md`](guias/agregar-un-pais.md).

## Paquetes (`/api/v1/packages`)

Módulo piloto (BE-08). Flujo y estados: [`04-flujos/paquete.md`](04-flujos/paquete.md). Cómo copiar esta estructura: [`guias/como-crear-un-modulo.md`](guias/como-crear-un-modulo.md).

| Método | Ruta | Roles | Qué hace |
|---|---|---|---|
| `POST` | `/api/v1/packages` | `reception`, `admin` | Registra un paquete y avisa a los residentes de la unidad |
| `GET` | `/api/v1/packages` | todos | Lista paginada. El residente solo ve sus unidades |
| `GET` | `/api/v1/packages/{package_id}` | todos | Detalle. El residente solo ve sus unidades |
| `POST` | `/api/v1/packages/{package_id}/deliver` | `reception`, `admin` | Marca el paquete como entregado |

Reglas comunes:

- El `building_id` sale de la sesión. Un paquete o unidad de otro edificio responde **404**.
- El cliente no manda el estado: lo pone el servidor. Si el body trae `status` o `building_id`, responde **422**.
- Cada cambio de estado deja una línea en `activity_log` (`package.registered`, `package.notified`, `package.delivered`) con `unit_id`.

### `POST /api/v1/packages`

```json
{
  "unit_id": "b5d6...",
  "recipient_user_id": null,
  "carrier": "Correo Argentino",
  "tracking_code": "AR123456",
  "description": "Caja mediana"
}
```

Solo `unit_id` es obligatorio. `recipient_user_id`, si viene, tiene que ser un residente activo de esa unidad.

- El paquete se crea en `received`. Si la unidad tiene residentes activos, se les avisa (`notify`, tipo `package.notified`) y pasa enseguida a `notified`. Si no tiene, queda en `received` y se puede entregar igual.
- Responde **201** con el paquete.

| Error | Cuándo |
|---|---|
| `403 FORBIDDEN_ROLE` | Lo intenta un residente |
| `404 RESOURCE_NOT_FOUND` | La unidad no existe o es de otro edificio |
| `409 UNIT_INACTIVE` | La unidad está archivada |
| `422 RECIPIENT_NOT_IN_UNIT` | El destinatario no es residente activo de la unidad |

### `GET /api/v1/packages`

Filtros opcionales: `status` (`received`, `notified`, `delivered`, `returned`), `unit_id`, `limit` (1–100, por defecto 20) y `offset`. Orden: del más nuevo al más viejo.

Si un residente filtra por una unidad que no es suya, responde **403** (igual que `GET /activity`). Una `unit_id` de otro edificio responde **404**.

```json
{
  "items": [
    {
      "id": "7f1c...",
      "building_id": "1a2b...",
      "unit_id": "b5d6...",
      "unit_code": "4B",
      "recipient_user_id": null,
      "carrier": "Correo Argentino",
      "tracking_code": "AR123456",
      "description": "Caja mediana",
      "status": "notified",
      "received_by_user_id": "9e8d...",
      "received_at": "2027-01-01T14:05:00Z",
      "notified_at": "2027-01-01T14:05:00Z",
      "delivered_by_user_id": null,
      "picked_up_by": null,
      "delivered_at": null,
      "returned_at": null,
      "created_at": "2027-01-01T14:05:00Z",
      "updated_at": "2027-01-01T14:05:00Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

### `GET /api/v1/packages/{package_id}`

Devuelve un paquete con el mismo formato que cada `item` de la lista. Si es de otro edificio, o un residente pide uno de otra unidad, responde **404**.

### `POST /api/v1/packages/{package_id}/deliver`

```json
{ "picked_up_by": "Lucía Gómez (titular)" }
```

- Guarda quién lo retiró, cuándo (`delivered_at`) y quién lo entregó (`delivered_by_user_id`). Avisa a los residentes (`package.delivered`).
- Se puede entregar desde `received` o `notified`. La fila se bloquea mientras tanto (`SELECT ... FOR UPDATE`), así dos entregas al mismo tiempo no pasan las dos.

| Error | Cuándo |
|---|---|
| `403 FORBIDDEN_ROLE` | Lo intenta un residente |
| `404 RESOURCE_NOT_FOUND` | No existe o es de otro edificio |
| `409 PACKAGE_ALREADY_DELIVERED` | Ya estaba entregado |
| `409 INVALID_STATE_TRANSITION` | Estaba devuelto (`returned`) |
| `422 VALIDATION_ERROR` | `picked_up_by` vacío |

