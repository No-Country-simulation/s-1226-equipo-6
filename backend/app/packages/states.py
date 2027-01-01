"""Estados y transiciones válidas de un paquete (docs/04-flujos/paquete.md).

Todo cambio de estado pasa por `assert_transition()` antes de tocar el modelo.
Para sumar un estado o una transición: cambiar primero el flujo en docs/04-flujos/
y después este diccionario.
"""

from app.core.errors import Conflict

RECEIVED = "received"
NOTIFIED = "notified"
DELIVERED = "delivered"
RETURNED = "returned"

STATUSES: tuple[str, ...] = (RECEIVED, NOTIFIED, DELIVERED, RETURNED)

# Estado actual -> estados a los que puede pasar. Los terminales no tienen salida.
TRANSITIONS: dict[str, frozenset[str]] = {
    RECEIVED: frozenset({NOTIFIED, DELIVERED, RETURNED}),
    NOTIFIED: frozenset({DELIVERED, RETURNED}),
    DELIVERED: frozenset(),
    RETURNED: frozenset(),
}


def assert_transition(current: str, target: str) -> None:
    """Valida que el paquete pueda pasar de `current` a `target`. Si no, 409.

    - Entregar algo ya entregado: `PACKAGE_ALREADY_DELIVERED` (lo pide DOC-04).
    - Cualquier otra transición no permitida: `INVALID_STATE_TRANSITION`.
    """
    if target in TRANSITIONS.get(current, frozenset()):
        return
    if current == DELIVERED and target == DELIVERED:
        raise Conflict("El paquete ya fue entregado.", code="PACKAGE_ALREADY_DELIVERED")
    raise Conflict(
        f"No se puede pasar el paquete de '{current}' a '{target}'.",
        code="INVALID_STATE_TRANSITION",
    )
