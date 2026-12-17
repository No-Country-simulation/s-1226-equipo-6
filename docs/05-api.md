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
| `401 Unauthorized` | No autenticado | Token ausente, inválido o expirado |
| `403 Forbidden` | Rol sin permiso | El usuario está autenticado, pero su rol no puede ejecutar la acción |
| `404 Not Found` | No encontrado / otro edificio | El recurso no existe **o pertenece a otro edificio** (no revelar existencia entre edificios) |
| `409 Conflict` | Conflicto de estado o regla | Transición de estado inválida (ej. entregar un paquete ya entregado) o superposición de reserva |
| `422 Unprocessable Entity` | Error de validación | Campos faltantes o con formato inválido en el body |

> **Regla de aislamiento multiedificio:** si un usuario intenta acceder a un recurso de otro edificio, la API responde **`404 Not Found`** (nunca `403`), para no confirmar la existencia de registros ajenos.

---

## Paginación

Los endpoints que devuelven colecciones aceptan los parámetros de consulta `limit` y `offset`:

- `limit`: cantidad máxima de elementos a devolver (valor por defecto recomendado: `20`, máximo: `100`).
- `offset`: cantidad de elementos a omitir desde el inicio (valor por defecto: `0`).

### Ejemplo de solicitud

```http
GET /api/v1/packages?limit=20&offset=0
Authorization: Bearer <access_token>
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
