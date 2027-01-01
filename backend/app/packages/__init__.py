"""Módulo de paquetes (BE-08): registrar, avisar y entregar. Es el módulo piloto.

Estructura que copian los demás módulos (ver docs/guias/como-crear-un-modulo.md):
- `models.py`: tabla `packages`.
- `states.py`: estados y transiciones válidas (`assert_transition`).
- `schemas.py`: lo que entra y sale de la API.
- `service.py`: reglas de negocio, log de actividad, notificaciones y commit.
- `router.py`: endpoints finos que solo arman dependencias y llaman al service.
"""
