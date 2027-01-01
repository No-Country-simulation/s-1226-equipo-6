# Cómo crear un módulo

Guía para armar un módulo de backend con la misma forma que **Paquetes (BE-08)**, el módulo piloto. La siguen BE-07, BE-10, BE-11 y BE-12.

La regla es simple: **copiá `backend/app/packages/` y cambiá los nombres.** Si algo de tu módulo no encaja en este molde, avisalo en el PR antes de inventar otra estructura.

## 1. Carpetas y archivos

```text
backend/app/packages/
├── __init__.py   # Docstring con qué hace el módulo
├── models.py     # Tabla(s) SQLAlchemy
├── states.py     # Estados y transiciones válidas (assert_transition)
├── schemas.py    # Lo que entra y sale de la API (Pydantic)
├── service.py    # Reglas de negocio, log, notificaciones y commit
└── router.py     # Endpoints finos
backend/alembic/versions/0004_packages.py
backend/tests/test_packages.py
```

Además hay que tocar:

| Archivo | Qué se agrega |
|---|---|
| `app/shared/registry.py` | El modelo nuevo, para que Alembic y los tests lo vean |
| `app/api/v1/__init__.py` | `api_v1_router.include_router(<modulo>_router)` |
| `app/seed.py` | La función `seed_<modulo>()` con datos demo |
| `docs/05-api.md` | Los endpoints, con ejemplos |

## 2. El camino de un pedido: router → service → schemas

```text
HTTP ─► router.py ─► service.py ─► models.py / log_activity() / notify()
          │              │
          │              └─ commit una sola vez al final
          └─ schemas.py valida el body y arma la respuesta
```

### `router.py`: solo dependencias

El router **no tiene lógica**. Arma las dependencias, llama al service y convierte el resultado en el schema de salida.

```python
Staff = Annotated[User, Depends(require_role("admin", "reception"))]

@router.post("", status_code=201, response_model=PackageRead)
def register_package(
    payload: PackageCreate,
    background_tasks: BackgroundTasks,
    db: Db,
    current_user: Staff,
    building_id: BuildingId,          # sale de get_current_building, nunca del cliente
) -> PackageRead:
    package = service.register_package(
        db, background_tasks, actor=current_user, building_id=building_id, data=payload
    )
    return PackageRead.model_validate(package)
```

- **Roles:** siempre con `require_role(...)`. No compares `current_user.role` en el router para dar permisos.
- **Edificio:** siempre `get_current_building`. Ningún endpoint recibe `building_id` en el body, la URL ni el query.
- **Residentes:** `get_resident_unit_ids` da sus unidades activas para filtrar.
- Documentá los errores posibles en `responses={...}` para que aparezcan en Swagger.

### `schemas.py`: contrato de la API

- Uno para crear (`PackageCreate`), uno por acción con body (`PackageDeliver`), uno de salida (`PackageRead`) y la página (`PackagePage`).
- `extra="forbid"` en los de entrada: si el cliente manda `status` o `building_id`, responde 422.
- El estado es un `Literal[...]`, así Swagger y Orval (front) conocen los valores.
- Textos con `StringConstraints(strip_whitespace=True, ...)`.

### `service.py`: las reglas

Cada cambio de estado sigue **siempre** estos pasos, en este orden:

1. **Buscar el recurso en el edificio** (`_get_package(db, building_id, id)`). Si no está o es de otro edificio: `NotFound` (404). Para una acción que cambia estado, usar `for_update=True` (bloquea la fila y evita dos entregas al mismo tiempo).
2. **`assert_transition(actual, nuevo)`**. Si no se puede: 409.
3. **Cambiar el modelo** (estado y fechas).
4. **`log_activity(...)`** con `from_status`, `to_status` y la `action` del flujo.
5. **`notify(...)`** a quien diga el flujo.
6. **`db.commit()`** una sola vez. Si algo falla antes, no queda nada a medias.

```python
def deliver_package(db, background_tasks, *, actor, building_id, package_id, picked_up_by):
    package = _get_package(db, building_id, package_id, for_update=True)   # 1
    states.assert_transition(package.status, states.DELIVERED)             # 2
    previous = package.status
    package.status = states.DELIVERED                                      # 3
    package.picked_up_by = picked_up_by
    package.delivered_at = _now()
    package.delivered_by_user_id = actor.id
    log_activity(db, actor=actor, building_id=building_id, entity_type="package",  # 4
                 entity_id=package.id, action="package.delivered", unit_id=package.unit_id,
                 from_status=previous, to_status=states.DELIVERED,
                 metadata={"picked_up_by": picked_up_by})
    notify(db, background_tasks, user_ids=..., type="package.delivered", payload={...})  # 5
    db.commit()                                                            # 6
    db.refresh(package)
    return package
```

Los errores salen de `app/core/errors.py` (`NotFound`, `Forbidden`, `Conflict`). Si necesitás un `code` propio, pasalo: `Conflict("...", code="UNIT_INACTIVE")`. El `detail` va en español y el `code` en inglés `UPPER_SNAKE_CASE`.

## 3. Estados y transiciones: `states.py`

Copiá la tabla del flujo (`docs/04-flujos/<flujo>.md`) a un diccionario. **Primero se cambia el flujo en docs y después el diccionario.**

```python
TRANSITIONS: dict[str, frozenset[str]] = {
    RECEIVED: frozenset({NOTIFIED, DELIVERED, RETURNED}),
    NOTIFIED: frozenset({DELIVERED, RETURNED}),
    DELIVERED: frozenset(),   # terminal
    RETURNED: frozenset(),    # terminal
}

def assert_transition(current: str, target: str) -> None:
    if target in TRANSITIONS.get(current, frozenset()):
        return
    if current == DELIVERED and target == DELIVERED:
        raise Conflict("El paquete ya fue entregado.", code="PACKAGE_ALREADY_DELIVERED")
    raise Conflict(..., code="INVALID_STATE_TRANSITION")
```

- Los estados válidos (`STATUSES`) salen de acá y los usa el `CHECK` del modelo: no se escriben dos veces.
- Errores con `code` propio (como `PACKAGE_ALREADY_DELIVERED`) solo si el flujo los pide. El resto usa `INVALID_STATE_TRANSITION`.
- Las transiciones automáticas (como `received → notified`) también pasan por `assert_transition` y se loguean con `actor=None` (queda `actor_type="system"`).

## 4. Registro de actividad y notificaciones

- **Una línea de `activity_log` por cada cambio de estado**, también al crear (`from_status=None`). Los nombres de `action` salen de la columna "Qué se escribe en `activity_log`" del flujo.
- Siempre con `unit_id`: así el evento aparece en la ficha de unidad (`GET /api/v1/activity?unit_id=...`).
- `metadata` lleva solo lo justo (`carrier`, `picked_up_by`, `reason`). **Nunca** datos personales de visitantes (D-08).
- `notify(db, background_tasks, user_ids=[...], type="<entidad>.<verbo>", payload={...})`. Mientras BE-09 no esté mergeada no hace nada. Cuando esté, no hay que cambiar tu código.

## 5. Modelo y migración

- Heredá `UUIDPkMixin, TimestampMixin, BuildingScopedMixin, Base`.
- Nombres, `CHECK` e índices: los de `docs/03-modelo-datos.md`.
- El `CHECK` de estados se arma con `STATUSES` de `states.py`.
- Sumá el modelo a `app/shared/registry.py` y generá la migración:

```bash
cd backend
uv run alembic revision --autogenerate -m "<modulo>" --rev-id 0005
```

Revisá el archivo generado: **sacá** el `alter_column` de `activity_log.metadata` que aparece siempre (ya existía antes), formateá con `uv run ruff format .` y probá `uv run alembic upgrade head`, `downgrade -1` y `upgrade head` otra vez. Máximo una migración por PR.

## 6. Seed

Agregá `seed_<modulo>(db, building)` en `app/seed.py` y llamala desde `seed_database`. Reglas:

- **Usá el service**, no crees filas a mano: así quedan el log y los avisos igual que en la app.
- **Idempotente:** si el edificio ya tiene datos de tu módulo, no hace nada.
- Datos fijos (sin azar), para que todos vean lo mismo.

## 7. Tests

Un archivo `tests/test_<modulo>.py`. Usá el fixture `world` y `login_as(user)` de `tests/test_packages.py`. Como mínimo:

| Test | Qué prueba |
|---|---|
| Flujo completo | Crear → cada transición → estado final, con las líneas de `activity_log` esperadas |
| Transición repetida o inválida | 409 con el `code` correcto, y que no cambió nada ni se agregó otro log |
| Rol sin permiso | 403 `FORBIDDEN_ROLE` |
| Residente | Solo ve lo de sus unidades |
| Otro edificio | 404 (nunca 403) en GET y en las acciones |
| Transiciones | Recorrer el diccionario: todas las válidas pasan y todas las inválidas dan 409 |
| Seed | Crea los datos y no los duplica si se corre dos veces |

Para verificar `notify()` sin BE-09, reemplazala en el test (`monkeypatch.setattr(service, "notify", ...)`) y revisá a quién se llamó.

Cobertura del service (tiene que ser mayor al 80%):

```bash
cd backend
uv run pytest tests/test_packages.py --cov=app.packages --cov-report=term-missing
```

## 8. Checklist antes del PR

- [ ] Flujo en `docs/04-flujos/` y diccionario de `states.py` iguales
- [ ] Ningún endpoint recibe `building_id`
- [ ] Cada cambio de estado deja una línea en `activity_log`
- [ ] `notify()` se llama donde el flujo lo pide
- [ ] Migración revisada (sin el `alter_column` de `activity_log`)
- [ ] `seed_<modulo>()` idempotente
- [ ] Tests en verde y cobertura del service > 80%
- [ ] `uv run ruff check .`, `uv run ruff format --check .` y `uv run mypy app` sin errores
- [ ] Endpoints documentados en `docs/05-api.md`