# 03 - Modelo de datos (DER)

Este documento define **todas las tablas del MVP**, sus columnas, relaciones, índices y constraints. Es la referencia única para escribir los modelos de SQLAlchemy y las migraciones de Alembic: si un modelo no coincide con este DER, se corrige el modelo o se actualiza este documento por PR, nunca las dos cosas por separado.

**Relación con DOC-04:** los estados, las transiciones y los datos que pide cada transición salen de `docs/04-flujos/`. Si este DER y un flujo no coinciden, **manda el flujo** y se corrige acá.

---

## 1. Reglas generales

Valen para **todas** las tablas salvo que se indique lo contrario.

| Regla | Cómo se aplica |
|---|---|
| Nombres de tablas | En inglés, `snake_case` y en plural (`packages`, `visits`, `reservations`). **Única excepción:** `activity_log`, que queda en singular como la nombra DOC-04. |
| Clave primaria | `id uuid` generado por la app (`uuid4`). |
| Fechas de auditoría | `created_at timestamptz NOT NULL DEFAULT now()` y `updated_at timestamptz NOT NULL DEFAULT now()`. |
| Aislamiento por edificio | Toda tabla operativa tiene `building_id uuid NOT NULL` con FK a `buildings`. Toda consulta filtra por el edificio del usuario. Un recurso de otro edificio responde **404**. |
| Estados | Columna `status varchar(30) NOT NULL` + `CHECK (status IN (...))` con los códigos en inglés de DOC-04. La etiqueta visible sale de i18n. |
| Transiciones | No se validan en la base. Las valida el servicio según la tabla de transiciones de cada flujo: transición inválida → **409**, rol sin permiso → **403**. |
| Sin borrado físico | No se hace `DELETE`. Se pasa a un estado terminal de DOC-04 (`delivered`, `returned`, `checked_out`, `closed`, `completed`, `rejected`, `cancelled`, `expired`, `released`). Las FK usan `ON DELETE RESTRICT`. |
| Fechas y horas de negocio | Siempre `timestamptz` (se guarda en UTC). "Hoy" y las ventanas de tiempo se calculan con `buildings.timezone`. |
| Teléfonos | `varchar(16)` en formato **E.164** (`+5491122334455`), validado en el schema de Pydantic. |
| Documento de identidad | `id_document_type varchar(20)` + `id_document_number varchar(30)`. Nunca `dni`. Los tipos válidos salen del catálogo del país (BE-18, D-10). |
| Reglas configurables | En `jsonb`: `buildings.settings` y `common_spaces.rules`. |
| Nombres de constraints | `pk_<tabla>`, `fk_<tabla>_<columna>`, `uq_<tabla>_<columnas>`, `ck_<tabla>_<regla>`, `ix_<tabla>_<columnas>`, `ex_<tabla>_<regla>`. Así Alembic genera nombres estables. |

**Qué no entra en el modelo (por decisión):**
- Monedas, impuestos, pagos ni expensas (D-02).
- `lease_end_date` en `unit_residents` (D-09). Si se necesita, se suma como columna nullable.

---

## 2. Vista general

Solo entidades y relaciones. El detalle de columnas está en las secciones 3 a 5.

```mermaid
erDiagram
  organizations ||--o{ buildings : administra
  buildings ||--o{ units : tiene
  buildings ||--o{ users : tiene
  units ||--o{ unit_residents : tiene
  users ||--o{ unit_residents : es
  buildings ||--o{ activity_log : registra
  users ||--o{ notifications : recibe

  units ||--o{ packages : recibe
  units ||--o{ visits : recibe
  visitors ||--o{ visits : realiza
  visits ||--o{ visit_passes : genera
  units ||--o{ service_requests : origina
  service_requests ||--o{ service_request_comments : tiene

  buildings ||--o{ common_spaces : tiene
  common_spaces ||--o{ reservations : "tiene (type=space)"
  units ||--o{ reservations : "hace (space o move)"
  reservations ||--o{ move_checklist_items : "tiene (type=move)"
```

> Todas las tablas de las secciones 3 a 5 tienen además una FK `building_id → buildings`. No se dibuja en la vista general para que el diagrama se pueda leer.

---

## 3. Tablas base

```mermaid
erDiagram
  organizations ||--o{ buildings : administra
  buildings ||--o{ units : tiene
  buildings ||--o{ users : tiene
  units ||--o{ unit_residents : tiene
  users ||--o{ unit_residents : es
  users ||--o{ activity_log : "es actor de"
  units ||--o{ activity_log : "aparece en"
  users ||--o{ notifications : recibe

  organizations {
    uuid id PK
    varchar name
    varchar status "active | inactive"
    timestamptz created_at
    timestamptz updated_at
  }

  buildings {
    uuid id PK
    uuid organization_id FK
    varchar name
    varchar address_line
    varchar city
    varchar country_code "ISO 3166-1 alfa-2, ej. AR"
    varchar locale "BCP 47, ej. es-AR"
    varchar timezone "IANA, ej. America/Argentina/Buenos_Aires"
    jsonb settings "reglas configurables del edificio"
    varchar status "active | inactive"
    timestamptz created_at
    timestamptz updated_at
  }

  units {
    uuid id PK
    uuid building_id FK
    varchar code "ej. 4B, unico por edificio"
    varchar floor "nullable"
    varchar unit_type "apartment | office | store | other"
    varchar status "active | inactive"
    timestamptz created_at
    timestamptz updated_at
  }

  users {
    uuid id PK
    uuid building_id FK
    varchar email UK "en minusculas"
    varchar password_hash "argon2"
    varchar full_name
    varchar phone "E.164, nullable"
    varchar id_document_type "nullable, catalogo del pais"
    varchar id_document_number "nullable"
    varchar role "admin | reception | resident"
    varchar status "active | inactive"
    timestamptz last_login_at "nullable"
    timestamptz created_at
    timestamptz updated_at
  }

  unit_residents {
    uuid id PK
    uuid building_id FK
    uuid unit_id FK
    uuid user_id FK
    varchar relationship "owner | tenant | family"
    bool is_primary_contact "titular de la unidad"
    varchar status "active | inactive"
    timestamptz created_at
    timestamptz updated_at
  }

  activity_log {
    uuid id PK
    uuid building_id FK
    varchar actor_type "user | system"
    uuid actor_user_id FK "nullable, null si actor_type=system"
    uuid unit_id FK "nullable, alimenta la ficha de unidad"
    varchar entity_type "package | visit | visitor | service_request | reservation"
    uuid entity_id
    varchar action "ej. package.delivered"
    varchar from_status "nullable"
    varchar to_status "nullable"
    jsonb metadata
    timestamptz created_at
    timestamptz updated_at
  }

  notifications {
    uuid id PK
    uuid building_id FK
    uuid user_id FK "destinatario"
    varchar channel "in_app | email"
    varchar template_key "clave i18n, ej. package.notified"
    jsonb params "variables del texto"
    varchar entity_type "nullable"
    uuid entity_id "nullable"
    varchar status "pending | sent | read | failed"
    timestamptz sent_at "nullable"
    timestamptz read_at "nullable"
    timestamptz created_at
    timestamptz updated_at
  }
```

### Detalle de constraints e índices

**`organizations`** (D-03)
- Una sola fila en el MVP. No tiene `building_id` porque está por encima del edificio.

**`buildings`**
- FK `organization_id → organizations.id`.
- `CHECK (country_code ~ '^[A-Z]{2}$')`. El valor tiene que existir en el catálogo de países (BE-18: AR y PE, `app/shared/countries.py`). Al insertar, si falta `locale`, `timezone` o `settings.visitor_data_retention_days`, se completan con los valores del país; si el país no está en el catálogo, falla con `UnsupportedCountryError`.
- `timezone` se valida en el servicio contra la base IANA (`zoneinfo`).
- `buildings` no tiene `building_id`: es la raíz del aislamiento.
- Índice: `ix_buildings_organization_id (organization_id)`.

**`units`**
- `UNIQUE (building_id, code)`.
- Índice: `ix_units_building_id_status (building_id, status)`.

**`users`**
- `UNIQUE (email)` + `CHECK (email = lower(email))`: garantiza unicidad sin distinguir mayúsculas/minúsculas a nivel base de datos.
- `CHECK (role IN ('admin', 'reception', 'resident'))`.
- **1 admin activo por edificio (D-03):** índice único parcial `uq_users_one_admin_per_building (building_id) WHERE role = 'admin' AND status = 'active'`.
- `CHECK ((id_document_type IS NULL) = (id_document_number IS NULL))`: o vienen los dos o ninguno.
- Índice: `ix_users_building_id_role_status (building_id, role, status)`.
- **No tiene `unit_id`** (D-04). La unidad de un residente se consulta por `unit_residents`.

**`unit_residents`** (D-04)
- FK `unit_id → units.id`, `user_id → users.id`.
- `CHECK (relationship IN ('owner', 'tenant', 'family'))`.
- Un vínculo activo por persona y unidad: `uq_unit_residents_active (unit_id, user_id) WHERE status = 'active'`.
- `is_primary_contact = true` identifica al **titular** que DOC-04 pide para cancelar visitas, reservas y mudanzas.
- Índices: `ix_unit_residents_unit_id_status (unit_id, status)`, `ix_unit_residents_user_id_status (user_id, status)`.
- Sin `lease_end_date` (D-09).

**`activity_log`**
- Se escribe solo con `log_activity()`, **una fila por cada transición** de los flujos de DOC-04. Es de solo inserción: `updated_at` existe por la regla general pero nunca cambia.
- `action` usa el formato `<entidad>.<verbo>` de DOC-04: `package.registered`, `visit.checked_in`, `request.resolved`, `reservation.released`, `move.completed`, `move.checklist_item_updated`, etc.
- El `actor_id = "system"` de DOC-04 se guarda como `actor_type = 'system'` y `actor_user_id = NULL`.
- `CHECK (actor_type IN ('user', 'system'))`, `CHECK ((actor_type = 'system') = (actor_user_id IS NULL))`.
- `CHECK (entity_type IN ('package', 'visit', 'visitor', 'service_request', 'reservation'))`. Las mudanzas usan `reservation` (ver sección 5) y la anonimización de visitantes por retención (D-08) usa `visitor`.
- Los datos extra de cada transición (`reason`, `picked_up_by`, `resolution_note`, `checklist_completed`, etc.) van en `metadata`. **Privacidad (D-08):** nunca guardar datos personales de visitantes (`full_name`, documento, teléfono) en `metadata`, ya que `activity_log` es de solo inserción y no se anonimiza.
- No tiene `status` porque no se edita ni se borra.
- Índices: `ix_activity_log_unit_id_created_at (unit_id, created_at DESC)` para la ficha de unidad, `ix_activity_log_entity (entity_type, entity_id)`, `ix_activity_log_building_id_created_at (building_id, created_at DESC)`.

**`notifications`**
- Se crea solo con `notify()`. Cada fila de la columna "Notifica a" de DOC-04 genera una notificación por destinatario y canal.
- Se guarda la **clave i18n** y sus parámetros, no el texto final: el front lo traduce según el `locale` (D-02).
- `CHECK (channel IN ('in_app', 'email'))`.
- Índices: `ix_notifications_user_id_status_created_at (user_id, status, created_at DESC)` para la campanita, `ix_notifications_building_id_status (building_id, status)` para reenviar emails fallidos.

---

## 4. Módulos operativos: paquetes, visitas y solicitudes

```mermaid
erDiagram
  units ||--o{ packages : recibe
  users ||--o{ packages : "registra o entrega"
  units ||--o{ visits : recibe
  visitors ||--o{ visits : realiza
  users ||--o{ visits : "crea o aprueba"
  visits ||--o{ visit_passes : genera
  units ||--o{ service_requests : origina
  users ||--o{ service_requests : crea
  service_requests ||--o{ service_request_comments : tiene
  users ||--o{ service_request_comments : escribe

  packages {
    uuid id PK
    uuid building_id FK
    uuid unit_id FK
    uuid recipient_user_id FK "nullable"
    varchar carrier "nullable, ej. Correo Argentino"
    varchar tracking_code "nullable"
    varchar description "nullable"
    uuid received_by_user_id FK "recepcion o admin"
    timestamptz received_at
    timestamptz notified_at "nullable"
    uuid delivered_by_user_id FK "nullable"
    varchar picked_up_by "nullable, quien retiro"
    timestamptz delivered_at "nullable"
    timestamptz returned_at "nullable"
    varchar status "received | notified | delivered | returned"
    timestamptz created_at
    timestamptz updated_at
  }

  visitors {
    uuid id PK
    uuid building_id FK
    varchar full_name
    varchar id_document_type "catalogo del pais"
    varchar id_document_number
    varchar phone "E.164, nullable"
    varchar status "active | anonymized"
    timestamptz anonymized_at "nullable"
    timestamptz created_at
    timestamptz updated_at
  }

  visits {
    uuid id PK
    uuid building_id FK
    uuid unit_id FK
    uuid visitor_id FK
    varchar entry_method "qr | manual_approval"
    uuid created_by_user_id FK "residente o recepcion"
    timestamptz expected_at "nullable"
    uuid approved_by_user_id FK "nullable, residente que aprueba sin QR"
    timestamptz approved_at "nullable"
    timestamptz approval_expires_at "nullable, timeout sin QR"
    uuid checked_in_by_user_id FK "nullable"
    timestamptz checked_in_at "nullable"
    uuid checked_out_by_user_id FK "nullable"
    timestamptz checked_out_at "nullable"
    varchar notes "nullable"
    varchar status "pre_authorized | pending_resident_ok | checked_in | checked_out | rejected | cancelled | expired"
    timestamptz created_at
    timestamptz updated_at
  }

  visit_passes {
    uuid id PK
    uuid building_id FK
    uuid visit_id FK
    varchar token_hash UK "nunca el token en claro"
    timestamptz expires_at "created_at + 24 hs"
    timestamptz used_at "nullable"
    uuid used_by_user_id FK "nullable, quien escaneo"
    varchar status "active | used | expired | revoked"
    timestamptz created_at
    timestamptz updated_at
  }

  service_requests {
    uuid id PK
    uuid building_id FK
    uuid unit_id FK "nullable si es de un espacio comun"
    uuid created_by_user_id FK
    uuid assigned_to_user_id FK "nullable"
    varchar type "incident | maintenance"
    varchar priority "low | medium | high | urgent"
    varchar category "nullable, plumbing | electrical | ..."
    varchar title
    text description
    text resolution_note "nullable"
    timestamptz started_at "nullable"
    timestamptz resolved_at "nullable"
    timestamptz closed_at "nullable"
    varchar status "open | in_progress | resolved | closed | cancelled"
    timestamptz created_at
    timestamptz updated_at
  }

  service_request_comments {
    uuid id PK
    uuid building_id FK
    uuid service_request_id FK
    uuid author_user_id FK
    text body
    bool is_internal "solo lo ve administracion"
    varchar status "visible | hidden"
    timestamptz created_at
    timestamptz updated_at
  }
```

### Detalle de constraints e índices

**`packages`** (flujo: `docs/04-flujos/paquete.md`)
- `CHECK (status IN ('received', 'notified', 'delivered', 'returned'))`.
- Al entregar, DOC-04 exige quién retiró y cuándo: `CHECK (status <> 'delivered' OR (picked_up_by IS NOT NULL AND delivered_at IS NOT NULL AND delivered_by_user_id IS NOT NULL))`.
- `CHECK (status <> 'returned' OR returned_at IS NOT NULL)`. El motivo de devolución va en `activity_log.metadata.reason`.
- `notified_at` se completa al pasar a `notified` (automático al despachar el aviso, BE-09).
- Índices: `ix_packages_building_id_status (building_id, status)` para la lista de recepción, `ix_packages_unit_id_created_at (unit_id, created_at DESC)` para la ficha de unidad, `ix_packages_status_notified_at (status, notified_at)` para las alertas de paquetes con varios días sin retirar (CU-PAQ-04).

**`visitors`** (D-08, D-10)
- Datos personales con **retención de 180 días**, configurable por edificio y país en `buildings.settings` (`visitor_data_retention_days`).
- Al vencer el plazo, el proceso de depuración pasa `status` a `anonymized`, completa `anonymized_at` y reemplaza `full_name`, `id_document_number` y `phone` por valores anónimos. **No se borra la fila** para no romper el historial de `visits` ni `activity_log`.
- `CHECK (status <> 'anonymized' OR anonymized_at IS NOT NULL)`.
- Índices: `ix_visitors_building_id_document (building_id, id_document_type, id_document_number)` para reconocer visitas frecuentes, `ix_visitors_building_id_status_created_at (building_id, status, created_at)` para el proceso de retención.

**`visits`** (flujo: `docs/04-flujos/visita.md`)
- `CHECK (status IN ('pre_authorized', 'pending_resident_ok', 'checked_in', 'checked_out', 'rejected', 'cancelled', 'expired'))`.
- `CHECK (entry_method IN ('qr', 'manual_approval'))`. Con QR arranca en `pre_authorized`; sin QR (registrada en portería) arranca en `pending_resident_ok`.
- `CHECK (entry_method <> 'manual_approval' OR approval_expires_at IS NOT NULL)`: el timeout de aprobación (ej. 30 min, configurable en `buildings.settings.visit_approval_timeout_minutes`) se fija al crear.
- `CHECK (status NOT IN ('checked_in', 'checked_out') OR checked_in_at IS NOT NULL)`.
- `CHECK (status <> 'checked_out' OR checked_out_at IS NOT NULL)`.
- `CHECK (entry_method <> 'manual_approval' OR status NOT IN ('checked_in', 'checked_out') OR approved_by_user_id IS NOT NULL)`: sin QR no hay ingreso sin aprobación del residente.
- Índices: `ix_visits_building_id_status_expected_at (building_id, status, expected_at)` para la agenda de recepción, `ix_visits_unit_id_created_at (unit_id, created_at DESC)`, `ix_visits_status_approval_expires_at (status, approval_expires_at)` para el vencimiento automático de `pending_resident_ok`.

**`visit_passes`** (D-05)
- **QR por visita, de un solo uso, vencimiento de 24 hs, token guardado como hash.**
- `UNIQUE (token_hash)`: el escaneo busca por hash.
- Un solo pase activo por visita: `uq_visit_passes_one_active (visit_id) WHERE status = 'active'`.
- `CHECK (expires_at > created_at)`, `CHECK ((status = 'used') = (used_at IS NOT NULL))`.
- Relación con el estado de la visita (la mantiene el servicio en la misma transacción):

| Transición de `visits` | Estado del pase |
|---|---|
| `pre_authorized → checked_in` | `active → used` |
| `pre_authorized → cancelled` | `active → revoked` |
| `pre_authorized → expired` | `active → expired` |

- Al escanear: se valida `status = 'active'` y `expires_at > now()` con `SELECT ... FOR UPDATE`, aunque la tarea de vencimiento todavía no haya corrido. Si falla, la API devuelve **409** (`VISIT_PASS_ALREADY_USED`, `VISIT_PASS_EXPIRED` o `VISIT_CANCELLED`).
- Índice: `ix_visit_passes_status_expires_at (status, expires_at)` para la tarea de vencimiento.

**`service_requests`** (flujo: `docs/04-flujos/solicitud.md`)
- `CHECK (status IN ('open', 'in_progress', 'resolved', 'closed', 'cancelled'))`.
- `CHECK (type IN ('incident', 'maintenance'))`, `CHECK (priority IN ('low', 'medium', 'high', 'urgent'))`. Otro valor → **422** desde Pydantic antes de llegar a la base.
- `CHECK (status <> 'resolved' OR resolved_at IS NOT NULL)`, `CHECK (status <> 'closed' OR closed_at IS NOT NULL)`.
- Si se reabre (`resolved → in_progress`), `resolved_at` y `resolution_note` vuelven a `NULL`; el historial queda en `activity_log`.
- Índices: `ix_service_requests_building_id_status (building_id, status)`, `ix_service_requests_unit_id_created_at (unit_id, created_at DESC)`, `ix_service_requests_assigned_to_status (assigned_to_user_id, status)`, `ix_service_requests_status_resolved_at (status, resolved_at)` para el cierre automático tras el plazo de conformidad.
- Las fotos adjuntas (BE-17, si sobra tiempo) no se modelan acá todavía.

**`service_request_comments`**
- Solo se pueden crear mientras la solicitud no esté en `closed` ni `cancelled` (lo valida el servicio, **409** si no).
- Índice: `ix_service_request_comments_request_created_at (service_request_id, created_at)`.

---

## 5. Espacios comunes, reservas y mudanzas

Siguiendo DOC-04, **una mudanza es una reserva especializada**: vive en `reservations` con `type = 'move'` y tiene su checklist en `move_checklist_items`. No hay tabla `move_requests`.

```mermaid
erDiagram
  buildings ||--o{ common_spaces : tiene
  common_spaces ||--o{ reservations : "tiene (type=space)"
  units ||--o{ reservations : hace
  users ||--o{ reservations : "reserva o revisa"
  reservations ||--o{ move_checklist_items : "tiene (type=move)"
  users ||--o{ move_checklist_items : marca

  common_spaces {
    uuid id PK
    uuid building_id FK
    varchar name "ej. SUM, Parrilla"
    varchar description "nullable"
    int capacity "nullable"
    jsonb rules "reglas de reserva configurables"
    varchar status "active | inactive | maintenance"
    timestamptz created_at
    timestamptz updated_at
  }

  reservations {
    uuid id PK
    uuid building_id FK
    varchar type "space | move"
    uuid common_space_id FK "nullable, obligatorio si type=space"
    varchar move_kind "nullable, move_in | move_out | unit_change"
    uuid unit_id FK
    uuid requested_by_user_id FK
    timestamptz start_at
    timestamptz end_at
    uuid reviewed_by_user_id FK "nullable, admin que aprueba o rechaza"
    timestamptz reviewed_at "nullable"
    timestamptz confirmed_at "nullable"
    timestamptz completed_at "nullable"
    timestamptz cancelled_at "nullable"
    timestamptz released_at "nullable"
    varchar status "pending | approved | confirmed | completed | rejected | cancelled | released"
    timestamptz created_at
    timestamptz updated_at
  }

  move_checklist_items {
    uuid id PK
    uuid building_id FK
    uuid reservation_id FK "solo reservas type=move"
    varchar item_key "clave i18n del item base"
    int position
    bool is_required
    bool is_checked
    uuid checked_by_user_id FK "nullable, admin o recepcion"
    timestamptz checked_at "nullable"
    varchar status "active | removed"
    timestamptz created_at
    timestamptz updated_at
  }
```

### Detalle de constraints e índices

**`common_spaces`**
- `UNIQUE (building_id, name)`.
- Índice: `ix_common_spaces_building_id_status (building_id, status)`.
- Valores por defecto de `rules` según **D-06 (provisoria)**:

```json
{
  "min_advance_hours": 48,
  "max_advance_days": 60,
  "requires_approval": false,
  "confirm_hours_before": 48,
  "release_hours_before": 24,
  "max_duration_hours": null
}
```

> `requires_approval` decide el estado inicial (DOC-04): `false` → se crea en `approved`; `true` → se crea en `pending`. `max_duration_hours` queda en `null` (sin tope) porque D-06 no fija duración máxima, pero el campo existe para poder agregarlo sin migración si se revisa la decisión.

**`reservations`** (flujos: `docs/04-flujos/reserva.md` y `docs/04-flujos/mudanza.md`, D-06, D-07)
- `CHECK (status IN ('pending', 'approved', 'confirmed', 'completed', 'rejected', 'cancelled', 'released'))`. Mismos estados para espacios y mudanzas.
- `CHECK (type IN ('space', 'move'))`.
- `CHECK ((type = 'space') = (common_space_id IS NOT NULL))`: una reserva de espacio siempre tiene espacio; una mudanza no.
- `CHECK ((type = 'move') = (move_kind IS NOT NULL))`, `CHECK (move_kind IS NULL OR move_kind IN ('move_in', 'move_out', 'unit_change'))`.
- `CHECK (end_at > start_at)`.
- `CHECK (status NOT IN ('rejected') OR reviewed_at IS NOT NULL)`.
- `CHECK (type <> 'move' OR status NOT IN ('approved', 'confirmed', 'completed') OR reviewed_by_user_id IS NOT NULL)`: **una mudanza nunca está aprobada sin un admin que la apruebe** (D-07).
- `CHECK (status <> 'confirmed' OR confirmed_at IS NOT NULL)`, `CHECK (status <> 'released' OR released_at IS NOT NULL)`.
- **Sin superposición en la base**, además de validarlo en el servicio. Estados activos según DOC-04: `pending`, `approved`, `confirmed`.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- Espacios comunes: no se pisan dos reservas del mismo espacio
ALTER TABLE reservations
  ADD CONSTRAINT ex_reservations_space_no_overlap
  EXCLUDE USING gist (
    common_space_id WITH =,
    tstzrange(start_at, end_at, '[)') WITH &&
  )
  WHERE (type = 'space' AND status IN ('pending', 'approved', 'confirmed'));

-- Mudanzas: no se pisan dos mudanzas en el mismo edificio
ALTER TABLE reservations
  ADD CONSTRAINT ex_reservations_move_no_overlap
  EXCLUDE USING gist (
    building_id WITH =,
    tstzrange(start_at, end_at, '[)') WITH &&
  )
  WHERE (type = 'move' AND status IN ('pending', 'approved', 'confirmed'));
```

- El rango `'[)'` permite reservas pegadas (una termina 18:00 y la otra empieza 18:00). Si se viola el constraint, el servicio responde **409** `RESERVATION_OVERLAP`.
- Reglas que dependen de `now()` y **no** van como `CHECK` (se validan en el servicio con la zona horaria del edificio):
  - Espacios: anticipación entre 48 h y 60 días (`422` fuera de rango).
  - Mudanzas: anticipación mínima de **14 días** (`422` `MOVE_MIN_NOTICE_NOT_MET`) y estado inicial siempre `pending`.
- Transiciones automáticas que dependen de estos campos (el disparador está pendiente por D-14):
  - `approved → released`: 24 h antes de `start_at` sin confirmar (espacios y mudanzas).
  - `confirmed → completed`: automática al pasar `end_at`, **solo para `type = 'space'`**. En mudanzas es manual y requiere checklist completo.
- Índices: `ix_reservations_space_start_at (common_space_id, start_at)` para el calendario, `ix_reservations_building_id_type_status (building_id, type, status)`, `ix_reservations_unit_id_created_at (unit_id, created_at DESC)`, `ix_reservations_status_start_at (status, start_at)` para la liberación automática, `ix_reservations_status_end_at (status, end_at)` para el cierre automático.

**`move_checklist_items`** (D-07)
- Solo cuelga de reservas con `type = 'move'` (lo valida el servicio: un `CHECK` no puede mirar otra tabla).
- `UNIQUE (reservation_id, item_key)`.
- `CHECK (is_checked = (checked_at IS NOT NULL))`, `CHECK (is_checked = (checked_by_user_id IS NOT NULL))`.
- Los ítems base se copian al aprobar la mudanza desde `buildings.settings.move_checklist`. Checklist base de DOC-04:

| `item_key` | Ítem |
|---|---|
| `move.checklist.service_elevator` | Reserva de ascensor de servicio y protección de cabina verificada |
| `move.checklist.transport_registered` | Datos del transporte / empresa de mudanza registrados en recepción |
| `move.checklist.allowed_schedule` | Horario permitido del edificio validado |
| `move.checklist.common_areas_inspected` | Inspección de espacios comunes sin daños al finalizar |

- Cada cambio de ítem escribe en `activity_log` con `action = 'move.checklist_item_updated'`.
- `confirmed → completed` falla con **409** `MOVE_CHECKLIST_INCOMPLETE` si existe algún ítem con `is_required = true`, `status = 'active'` e `is_checked = false`.
- Índice: `ix_move_checklist_items_reservation_position (reservation_id, position)`.

---

## 6. Estados por tabla (cruce con DOC-04)

| Tabla | Estados (`CHECK`) | Terminales | Flujo |
|---|---|---|---|
| `packages` | `received`, `notified`, `delivered`, `returned` | `delivered`, `returned` | `paquete.md` |
| `visits` | `pre_authorized`, `pending_resident_ok`, `checked_in`, `checked_out`, `rejected`, `cancelled`, `expired` | `checked_out`, `rejected`, `cancelled`, `expired` | `visita.md` |
| `visit_passes` | `active`, `used`, `expired`, `revoked` | `used`, `expired`, `revoked` | `visita.md` (derivado) |
| `service_requests` | `open`, `in_progress`, `resolved`, `closed`, `cancelled` | `closed`, `cancelled` | `solicitud.md` |
| `reservations` (`space`) | `pending`, `approved`, `confirmed`, `completed`, `rejected`, `cancelled`, `released` | `completed`, `rejected`, `cancelled`, `released` | `reserva.md` |
| `reservations` (`move`) | ídem | ídem | `mudanza.md` |

Las tablas maestras (`organizations`, `buildings`, `units`, `users`, `unit_residents`, `common_spaces`) usan `active | inactive` (más `maintenance` en espacios) y no tienen flujo en DOC-04.

---

## 7. Tareas programadas y qué índice usan

DOC-04 marca estas transiciones como `system (tarea programada)`. El mecanismo que las dispara está **pendiente** (D-14 negada), pero el modelo ya deja los campos e índices listos.

| Tarea | Condición | Resultado | Índice |
|---|---|---|---|
| Vencer QR | `visit_passes.status = 'active'` y `expires_at <= now()` | visita `pre_authorized → expired`, pase `→ expired` | `ix_visit_passes_status_expires_at` |
| Vencer espera sin QR | `visits.status = 'pending_resident_ok'` y `approval_expires_at <= now()` | `→ expired` | `ix_visits_status_approval_expires_at` |
| Liberar reservas y mudanzas | `reservations.status = 'approved'` y `start_at - 24 h <= now()` | `→ released` | `ix_reservations_status_start_at` |
| Completar reservas de espacio | `type = 'space'`, `status = 'confirmed'` y `end_at <= now()` | `→ completed` | `ix_reservations_status_end_at` |
| Cerrar solicitudes resueltas | `status = 'resolved'` y `resolved_at + plazo <= now()` | `→ closed` | `ix_service_requests_status_resolved_at` |
| Alertar paquetes sin retirar | `status = 'notified'` y `notified_at + N días <= now()` | sin cambio de estado | `ix_packages_status_notified_at` |
| Anonimizar visitantes | `visitors.status = 'active'` y `created_at + retención <= now()` | `→ anonymized` | `ix_visitors_building_id_status_created_at` |

Toda tarea escribe en `activity_log` con `actor_type = 'system'`.

---

## 8. Resumen de índices principales

| Tabla | Índice | Para qué |
|---|---|---|
| `units` | `(building_id, status)` | Listado de unidades activas |
| `users` | `(building_id, role, status)` | Login por rol y listados |
| `users` | único parcial `(building_id)` admin activo | 1 admin por edificio (D-03) |
| `unit_residents` | `(unit_id, status)` / `(user_id, status)` | Residentes de una unidad / unidades de un residente |
| `activity_log` | `(unit_id, created_at DESC)` | Ficha de unidad |
| `activity_log` | `(entity_type, entity_id)` | Historial de un objeto |
| `notifications` | `(user_id, status, created_at DESC)` | Notificaciones no leídas |
| `login_attempts` | `(email, ip_address, attempted_at)` | Bloqueo de login (SEC-01) |
| `packages` | `(building_id, status)` | Paquetes pendientes en recepción |
| `packages` | `(unit_id, created_at DESC)` | Ficha de unidad |
| `visitors` | `(building_id, id_document_type, id_document_number)` | Visitante frecuente |
| `visits` | `(building_id, status, expected_at)` | Agenda de recepción |
| `visit_passes` | único `(token_hash)` | Escaneo del QR |
| `visit_passes` | único parcial `(visit_id)` activo | 1 QR activo por visita (D-05) |
| `service_requests` | `(building_id, status)` | Bandeja de administración |
| `reservations` | `(common_space_id, start_at)` | Calendario del espacio |
| `reservations` | 2 `EXCLUDE` gist por rango | Sin superposición de espacios ni de mudanzas |

Más los índices de tareas programadas de la sección 7. Regla práctica: toda FK lleva índice, y todo listado por edificio arranca con `building_id`.

---

## 9. Decisiones que impactan en el modelo

| Decisión | Impacto en el DER |
|---|---|
| D-02 | `country_code`, `locale` y `timezone` en `buildings`. Estados en inglés con etiquetas por i18n. Sin columnas de moneda ni montos. |
| D-03 | Tabla `organizations` con 1 fila. Índice único parcial de admin por edificio. |
| D-04 | `unit_residents` con `relationship` e `is_primary_contact` (titular). Sin `unit_id` en `users`. |
| D-05 | `visit_passes` con `token_hash`, `expires_at` y `used_at`. |
| D-06 (provisoria) | `common_spaces.rules` con valores por defecto, `requires_approval` define el estado inicial, `max_duration_hours` en `null`. Constraint de no superposición. |
| D-07 | Mudanza = `reservations` con `type = 'move'`, aprobación obligatoria por admin, 14 días de anticipación y `move_checklist_items`. |
| D-08 | `visitors.status = anonymized` + `anonymized_at`. Plazo en `buildings.settings`. |
| D-09 (provisoria) | Sin `lease_end_date`. |
| D-10 | `id_document_type` + `id_document_number` en `users` y `visitors`. |
| D-14 (negada) | Las 7 tareas programadas de la sección 7 quedan modeladas con sus índices, pero falta definir quién las dispara. |
| D-15 (negada) | Nombres de tablas y columnas en inglés por coherencia con el glosario y con DOC-04. Ver duda 3. |

---

## 10. Dudas abiertas para la revisión del PR

1. **`users.building_id`**: hoy un usuario pertenece a un solo edificio. Si un residente tuviera unidades en dos edificios, necesitaría dos cuentas. Para el MVP de 1 edificio alcanza; ¿lo dejamos así? *(equipo de back)*
2. **`service_requests.category`**: DOC-04 solo exige `type` y `priority`. `category` quedó como nullable; si nadie la usa en el MVP, se saca. *(equipo de back)*
3. **Login y seguridad (SEC-01)**: si el límite de intentos o las sesiones necesitan tabla propia, la agrega SEC-01. SEC-01 está a nombre de Héctor, que no está disponible: hay que definir quién la toma.
4. **Catálogo de países (BE-18)**: vive en código (`app/shared/countries.py`), no en una tabla. Guía: [`guias/agregar-un-pais.md`](guias/agregar-un-pais.md).

> **Resuelto con DOC-04:** la duda sobre `move_requests` se cerró. Las mudanzas son reservas con `type = 'move'`, como define `mudanza.md`.
>
> **Resuelto:** la tabla de auditoría se llama `activity_log` (singular), igual que en DOC-04, para no tener que ajustar los flujos.

---

## 11. Checklist de la tarjeta

- [x] `docs/03-modelo-datos.md` con `erDiagram` de Mermaid.
- [x] Tablas base: `organizations`, `buildings`, `units`, `users`, `unit_residents`, `activity_log`, `notifications`.
- [x] Tablas de módulos: `packages`, `visitors`, `visits`, `visit_passes`, `service_requests`, `service_request_comments`, `common_spaces`, `reservations`, `move_checklist_items`.
- [x] `building_id` en toda tabla operativa, PK UUID, `timestamptz`, estados con `CHECK`, sin borrado físico.
- [x] Estados alineados con DOC-04 (sección 6).
- [x] Campos multi-país: `country_code`, `locale`, `timezone`, documento genérico y E.164.
- [x] Índices principales listados.
- [ ] Revisión del equipo de backend en el PR.
- [ ] PR revisado por el acompañante (Juan), CI en verde.