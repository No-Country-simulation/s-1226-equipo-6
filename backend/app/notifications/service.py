"""Contrato de notificaciones. BE-09 implementa el cuerpo de `notify()`.

Existe desde BE-03 para que BE-08 y los demás módulos ya puedan llamarla sin
esperar a BE-09. Cuando BE-09 la implemente, nadie tiene que cambiar su código.
"""

import uuid
from collections.abc import Sequence
from typing import Any

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session


def notify(
    db: Session,
    background_tasks: BackgroundTasks,
    *,
    user_ids: Sequence[uuid.UUID],
    type: str,
    payload: dict[str, Any],
) -> None:
    """Notifica a uno o varios usuarios. Por ahora no hace nada.

    Args:
        db: sesión del request (BE-09 guarda acá las filas de `notifications`).
        background_tasks: tareas en segundo plano de FastAPI (BE-09 manda el email).
        user_ids: destinatarios.
        type: clave i18n de la notificación, ej. `package.notified`.
        payload: variables del texto, ej. `{"unit_code": "4B"}`. Sin datos sensibles.
    """
    pass
