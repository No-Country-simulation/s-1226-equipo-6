# Guía de contribución

Convenciones de trabajo del equipo **EdiFlow** para Git, Pull Requests, código, migraciones y Definition of Done (DoD). Todo cambio entra por rama y Pull Request aprobado para mantener trazabilidad y revisiones ágiles entre los dos turnos del equipo.

## Flujo rápido

1. Crear una rama desde `dev` siguiendo el formato `tipo/ID-descripcion`.
2. Hacer commits pequeños con formato **Conventional Commits**.
3. Abrir un Pull Request hacia `dev` completando la [plantilla de PR](.github/pull_request_template.md).
4. Solicitar revisión al acompañante de la tarjeta (mínimo **1 aprobación** y CI en verde).
5. Hacer merge a `dev` y actualizar el estado de la tarjeta en el tablero.
6. Cuando un hito está integrado y validado en `dev`, promoverlo a `main` mediante Pull Request (`dev` → `main`).

---

## Ramas

El repositorio sigue un modelo **Gitflow simplificado** (`main` ← `dev` ← ramas de trabajo):

| Rama | Rol | Regla |
|---|---|---|
| `main` | Rama estable (demo / producción) | Nunca push directo. Recibe cambios desde `dev` mediante PR (salvo excepciones puntuales de documentación acordadas por el equipo). |
| `dev` | Rama de integración de desarrollo | Nunca push directo. Todas las ramas de trabajo salen de `dev` y vuelven a `dev` mediante PR aprobado. |
| `tipo/ID-descripcion` | Rama de trabajo por tarjeta | Se crea desde `dev` y se elimina tras el merge. |

Formato obligatorio para ramas de trabajo:

```text
tipo/ID-descripcion
```

| Prefijo | Cuándo usarlo | Ejemplo |
|---|---|---|
| `feat/` | Nueva funcionalidad o endpoint | `feat/BE-08-paquetes` |
| `fix/` | Corrección de un error | `fix/FE-04-boton-entregar` |
| `docs/` | Documentación y plantillas | `docs/DOC-04-estados` |
| `test/` | Pruebas unitarias, de API o integración | `test/QA-01-fixtures-roles` |
| `refactor/` | Mejora interna sin cambio funcional | `refactor/BE-05-service-visitas` |
| `chore/` | Configuración, CI, dependencias o tooling | `chore/INF-01-setup-ci` |

---

## Commits (Conventional Commits)

Los mensajes de commit siguen el estándar [Conventional Commits](https://www.conventionalcommits.org/):

```text
tipo(alcance opcional): descripción breve en imperativo
```

| Tipo | Uso | Ejemplo |
|---|---|---|
| `feat:` | Nueva funcionalidad | `feat(packages): add register package endpoint` |
| `fix:` | Corrección de bug | `fix(auth): reject expired refresh token` |
| `docs:` | Cambios en documentación | `docs(api): document pagination and error format` |
| `test:` | Agregar o corregir tests | `test(visits): add cross-building isolation tests` |
| `refactor:` | Refactor sin cambio de comportamiento | `refactor(units): extract unit query helper` |
| `chore:` | Tareas de mantenimiento, CI o config | `chore(ci): add ruff and mypy checks` |

---

## Pull Requests y revisiones

- **Sin push directo a `main` ni a `dev`:** todo cambio entra mediante Pull Request.
- **Rama destino:** las tareas de desarrollo apuntan a `dev`; los cortes estables se promueven de `dev` a `main` por PR.
- **Aprobación obligatoria:** se requiere al menos **1 aprobación** (prioritariamente del acompañante asignado a la tarjeta) y todos los checks de CI en verde.
- **PRs enfocados:** un PR por tarjeta o unidad lógica de trabajo. Si una tarea es grande, dividir en PRs encadenados (por ejemplo, contrato primero y luego implementación).
- **Plantilla obligatoria:** completar todos los campos de [`.github/pull_request_template.md`](.github/pull_request_template.md).

---

## Base de datos y migraciones

- **Una migración de Alembic por PR:** evitar acumular múltiples archivos de migración dentro del mismo PR. Si hubo ajustes durante el desarrollo, consolidarlos en una sola migración antes de pedir revisión.
- **Revisar la migración generada:** verificar siempre tanto `upgrade()` como `downgrade()` antes de hacer push.
- **Aislamiento multiedificio:** toda tabla de negocio debe incluir `building_id` y las consultas deben filtrar siempre por el edificio del usuario autenticado.
- **Trazabilidad:** cada cambio de estado relevante debe registrar una entrada en `activity_log`.

---

## Regla de idioma

| Elemento | Idioma | Notas |
|---|---|---|
| Código fuente (variables, funciones, clases, módulos) | **Inglés** | Consistencia en todo el repositorio |
| Tablas, columnas y migraciones de base de datos | **Inglés** | Ej.: `packages`, `building_id`, `created_at` |
| Endpoints de la API y códigos de error | **Inglés** | Ej.: `GET /api/v1/packages`, `PACKAGE_ALREADY_DELIVERED` |
| Textos visibles al usuario (UI y mensajes de respuesta) | **Español** | Siempre desde archivos de traducción / i18n (ver tarjetas `FE-01` y `BE-09`), nunca hardcodeados |
| Documentación del equipo (`docs/`, issues, PRs) | **Español** | Claro y conciso |

---

## Seguridad y secretos

- Nunca subir credenciales, tokens ni archivos `.env` al repositorio.
- Cualquier variable nueva debe documentarse con un valor de ejemplo ficticio en `.env.example`.

---

## Definition of Done (DoD)

Una tarjeta se considera terminada cuando cumple todos estos puntos:

- [ ] **Código implementado** siguiendo las convenciones de estilo, tipado, idioma y arquitectura del proyecto.
- [ ] **Tests agregados y en verde** cubriendo el camino feliz y los casos críticos (roles, aislamiento por edificio y estados inválidos cuando aplique).
- [ ] **Documentación actualizada** si cambió algún endpoint, flujo, variable de entorno o decisión técnica.
- [ ] **PR aprobado** por al menos 1 integrante del equipo (acompañante de la tarjeta) y con plantilla completa.
- [ ] **CI en verde** (linter, type-checker y suite de tests sin errores).
- [ ] **Sin secretos expuestos** y, si aplica, con una única migración de Alembic revisada.

---

## Referencias útiles

- [Convenciones de la API](docs/05-api.md)
- [Índice de documentación](docs/README.md)
- [Plantilla de Pull Request](.github/pull_request_template.md)
- [Plantilla de tarea (Issue)](.github/ISSUE_TEMPLATE/tarea.md)
