# Guía: sumar un país a EdiFlow

Todo lo que cambia entre países vive en un solo lugar: el catálogo `COUNTRIES` de `backend/app/shared/countries.py` (BE-18). Sumar un país es **agregar datos, no tocar módulos**. Ningún módulo hace `if country == ...`.

Países disponibles hoy: **AR** (Argentina) y **PE** (Perú).

## Qué define cada país

| Campo | Para qué se usa | Ejemplo (PE) |
|---|---|---|
| `name` | Nombre visible del país | `"Perú"` |
| `default_locale` | Locale BCP 47 que toma el edificio si no se indica otro (D-02) | `"es-PE"` |
| `default_timezone` | Zona horaria IANA por defecto del edificio | `"America/Lima"` |
| `phone_prefix` | Prefijo E.164. El front lo muestra delante del teléfono | `"+51"` |
| `id_document_types` | Tipos de documento válidos (D-10) | `["DNI", "CE", "PASSPORT"]` |
| `visitor_retention_days` | Días que se guardan los datos de visitantes (D-08, BE-15) | `180` |

## Pasos

### 1. Agregar la entrada en `COUNTRIES`

En `backend/app/shared/countries.py`, la clave es el código **ISO 3166-1 alfa-2** en mayúsculas:

```python
    "UY": {
        "name": "Uruguay",
        "default_locale": "es-UY",
        "default_timezone": "America/Montevideo",
        "phone_prefix": "+598",
        "id_document_types": ["CI", "PASSPORT"],
        "visitor_retention_days": 180,
    },
```

Revisá:

- Que la zona horaria exista en la base IANA: `python -c "from zoneinfo import ZoneInfo; ZoneInfo('America/Montevideo')"`.
- Que los tipos de documento estén en mayúsculas y sin espacios (`CI`, no `c.i.`). El backend los guarda así.
- Que los días de retención respeten la ley de datos personales del país. Si no hay certeza, dejá `180` y anotalo como duda en la tarjeta.

Con esto ya funcionan solos:

- Los edificios con ese `country_code` toman `locale`, `timezone` y `settings.visitor_data_retention_days` por defecto.
- `GET /api/v1/meta/country` devuelve la configuración del país.
- Los validadores `IdDocumentType` y `PhoneE164` aceptan los documentos y teléfonos del país.

### 2. Archivo de traducción `es-XX` (solo si hace falta)

El front hoy solo tiene `frontend/src/i18n/locales/es-AR/`. Si el país usa palabras distintas (por ejemplo "departamento" o "depa"), copiá esa carpeta a `es-XX/` y cambiá solo los textos que difieren. Registrar el locale nuevo en `frontend/src/i18n/index.ts` le corresponde al equipo de front.

Si el texto es el mismo, no hace falta: el front cae en `es-AR` como respaldo.

Las etiquetas de los tipos de documento (`DNI`, `CE`, `PASSPORT`) se traducen en el front. Sumá las nuevas al archivo de traducción.

### 3. Seed (si querés datos de demo del país)

`backend/app/seed.py` tiene su propio `LOCALE_PROFILES` con ciudad, dirección y datos para Faker. Agregá un perfil para `es_XX` con el mismo `country_code`, `timezone` y `document_type` que pusiste en el catálogo.

### 4. Tests

`tests/test_countries.py` recorre todo el catálogo, así que el país nuevo queda cubierto. Corré:

```bash
cd backend
uv run pytest tests/test_countries.py
```

### 5. PR

Un PR chico con el país nuevo, las traducciones (si hacen falta) y el perfil del seed. Avisá a QA (QA-07, pruebas multi-país).

## Cómo usar el catálogo en un módulo nuevo

- **Valores del país:** `country_defaults(country_code)`. Nunca escribas a mano `"+54"` o `"America/Lima"`.
- **País del usuario en un endpoint:** la dependencia `get_current_country_code` de `app/core/deps.py`.
- **Validar documento y teléfono:** en el schema usá `IdDocumentType` y `PhoneE164` (`app/shared/validators.py`). En el endpoint o el service, revalidá con el país del edificio:

```python
from app.core.deps import get_current_country_code
from app.shared.validators import IdDocumentType, PhoneE164, validate_for_country


class VisitorIn(BaseModel):
    full_name: str
    id_document_type: IdDocumentType
    id_document_number: str
    phone: PhoneE164 | None = None


@router.post("/visitors", status_code=201)
def create_visitor(
    payload: VisitorIn,
    country_code: Annotated[str, Depends(get_current_country_code)],
    ...
) -> VisitorOut:
    payload = validate_for_country(payload, country_code)  # 422 si no corresponde al país
    ...
```

El teléfono se recibe **con prefijo** (`+51 987 654 321`) y se guarda en E.164 (`+51987654321`). El front arma el prefijo con `phone_prefix` de `/meta/country`.