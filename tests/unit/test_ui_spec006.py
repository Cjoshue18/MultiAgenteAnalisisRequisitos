from src.ui.navigation import (
    PAGINAS,
    aplicar_redireccion_nuevo_analisis,
    consumir_redireccion_pendiente,
    debe_mostrar_detalle,
)


def test_req_02_nuevo_analisis_oculta_detalle_e_historial() -> None:
    historial = [{"analisis_id": "ANA-1", "estado": "APROBADO"}]
    assert debe_mostrar_detalle("➕ Nuevo análisis", historial) is False
    assert debe_mostrar_detalle("➕ Nuevo análisis", []) is False


def test_req_03_panel_e_historial_muestran_detalle_y_transicion_tras_envio() -> None:
    historial = [{"analisis_id": "ANA-1", "estado": "PENDIENTE_APROBACION"}]
    assert debe_mostrar_detalle("🏠 Panel general", historial) is True
    assert debe_mostrar_detalle("🕘 Historial", historial) is True
    assert debe_mostrar_detalle("🏠 Panel general", []) is False

    estado: dict = {"pagina_activa": "➕ Nuevo análisis"}
    aplicar_redireccion_nuevo_analisis(estado, "ANA-99")
    assert estado["analisis_id"] == "ANA-99"
    assert estado["_redirigir_pagina"] == PAGINAS[0]

    consumir_redireccion_pendiente(estado)
    assert estado["pagina_activa"] == "🏠 Panel general"
    assert "_redirigir_pagina" not in estado
