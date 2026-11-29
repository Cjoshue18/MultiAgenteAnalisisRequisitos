from collections.abc import MutableMapping
from typing import Any

PAGINAS: tuple[str, ...] = ("🏠 Panel general", "➕ Nuevo análisis", "🕘 Historial")


def debe_mostrar_detalle(pagina: str, historial: list[dict[str, Any]]) -> bool:
    """Oculta el selector y detalle de análisis previos en la pestaña de nueva solicitud."""
    return bool(historial) and pagina != "➕ Nuevo análisis"


def aplicar_redireccion_nuevo_analisis(session_state: MutableMapping[str, Any], analisis_id: str) -> None:
    """Programa la transición automática al panel general tras crear un nuevo análisis."""
    session_state["analisis_id"] = analisis_id
    session_state["_redirigir_pagina"] = PAGINAS[0]


def consumir_redireccion_pendiente(session_state: MutableMapping[str, Any]) -> None:
    """Aplica la redirección pendiente antes de instanciar el widget de navegación."""
    if "_redirigir_pagina" in session_state:
        session_state["pagina_activa"] = session_state.pop("_redirigir_pagina")
