import warnings
from unittest.mock import Mock
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from src.agents.common import consolidar_requisitos_incrementales
from src.agents.inconsistency_agent import nodo_inconsistencias
from src.graph.workflow import construir_grafo, crear_serde_seguro
from src.persistence.repository import RepositorioSQLite
from src.schemas.contracts import (
    CasoUso,
    DecisionRevision,
    Inconsistencia,
    RequisitoFuncional,
    RequisitoNoFuncional,
    SalidaCasosUso,
    SalidaInconsistencias,
    SalidaRF,
    SalidaRNF,
)
from src.services.orchestrator import OrquestadorService

TEXTO = "El alumno solicita préstamos de libros y paga multas por retraso en el sistema."


def _rf(codigo: str, desc: str) -> RequisitoFuncional:
    return RequisitoFuncional(
        id=codigo,
        nombre=f"Req {codigo}",
        descripcion=desc,
        actores=["Alumno"],
        referencia_texto="solicita préstamos",
    )


def _rnf(codigo: str, desc: str) -> RequisitoNoFuncional:
    return RequisitoNoFuncional(
        id=codigo,
        categoria_iso="Usabilidad",
        descripcion=desc,
        metrica_objetiva="Claridad",
        valor_umbral="100%",
    )


def test_req_04_inconsistencia_acepta_tipo_redundancia():
    inc = Inconsistencia(
        tipo="redundancia",
        severidad="Media",
        descripcion="RF-02 y RF-05 describen exactamente el mismo registro de préstamo.",
        elementos_afectados=["RF-02", "RF-05"],
        pregunta_clarificacion="¿Deseas fusionar RF-02 y RF-05 en un solo requisito?",
    )
    assert inc.tipo == "redundancia"


def test_req_02_consolidacion_incremental_respeta_actualizados_y_rescata_omitidos():
    vigentes = [
        _rf("RF-01", "Pago 1:1 original"),
        _rf("RF-02", "Catálogo por ISBN"),
        _rf("RF-03", "Registro de usuarios"),
    ]
    generados = [
        _rf("RF-01", "Pago en cuotas según aclaración"),
        _rf("RF-02", "Catálogo por ISBN editado"),
        _rf("RF-04", "Suspensión por retraso"),
    ]

    resultado = consolidar_requisitos_incrementales(vigentes, generados)
    por_id = {item.id: item for item in resultado}

    assert set(por_id) == {"RF-01", "RF-02", "RF-03", "RF-04"}
    assert por_id["RF-01"].descripcion == "Pago en cuotas según aclaración"
    assert por_id["RF-02"].descripcion == "Catálogo por ISBN editado"
    assert por_id["RF-03"].descripcion == "Registro de usuarios"
    assert por_id["RF-04"].descripcion == "Suspensión por retraso"


def test_req_03_inconsistencias_recibe_respuestas_y_comentarios_en_prompt():
    prompts: list[str] = []

    def generar(esquema, instrucciones):
        prompts.append(instrucciones)
        return SalidaInconsistencias(inconsistencias=[])

    cliente = Mock()
    cliente.generar.side_effect = generar

    state = {
        "texto_usuario": TEXTO,
        "requisitos_funcionales": [_rf("RF-01", "Pago en cuotas")],
        "requisitos_no_funcionales": [_rnf("RNF-01", "Respuesta rápida")],
        "inconsistencias": [
            Inconsistencia(
                tipo="ambigüedad",
                severidad="Alta",
                descripcion="Deuda 1:1",
                pregunta_clarificacion="¿Se permiten cuotas?",
                respuesta_analista="Sí, en cuotas",
            )
        ],
        "respuestas_clarificacion": {"0": "Sí, en cuotas"},
        "comentarios_analista": "Agrega suspensión si hay retraso",
    }

    res = nodo_inconsistencias(state, cliente)
    assert res["inconsistencias"] == []
    assert "Sí, en cuotas" in prompts[0]
    assert "Agrega suspensión si hay retraso" in prompts[0]
    assert "redundancia" in prompts[0].lower()


def test_req_01_grafo_regenerar_reenvia_a_rf_y_rnf_con_aclaraciones():
    llamadas: list[tuple[str, str]] = []
    inc_inicial = Inconsistencia(
        tipo="ambigüedad",
        severidad="Alta",
        descripcion="Deuda 1:1",
        pregunta_clarificacion="¿Cuotas?",
    )

    def generar(esquema, instrucciones):
        llamadas.append((esquema.__name__, instrucciones))
        if esquema is SalidaRF:
            if "ACLARACIONES DEL ANALISTA" in instrucciones:
                return SalidaRF(requisitos=[_rf("RF-01", "Pago en cuotas"), _rf("RF-02", "Días de suspensión")])
            return SalidaRF(requisitos=[_rf("RF-01", "Pago único 1:1 por préstamo")])
        if esquema is SalidaRNF:
            return SalidaRNF(requisitos=[_rnf("RNF-01", "Tiempo de respuesta menor a 2s")])
        if esquema is SalidaInconsistencias:
            if "ACLARACIONES DEL ANALISTA" in instrucciones:
                return SalidaInconsistencias(inconsistencias=[])
            return SalidaInconsistencias(inconsistencias=[inc_inicial])
        return SalidaCasosUso(
            casos_uso=[
                CasoUso(
                    id="CUS-01",
                    nombre="Gestionar deuda",
                    actor_principal="Alumno",
                    precondiciones=["Préstamo activo"],
                    flujo_principal=["1. Pagar en cuotas."],
                    flujos_alternativos=[],
                    postcondiciones=["Deuda saldada"],
                    rf_relacionados=["RF-01"],
                )
            ]
        )

    cliente = Mock()
    cliente.generar.side_effect = generar
    grafo = construir_grafo(cliente, checkpointer=InMemorySaver(serde=crear_serde_seguro()))
    cfg = {"configurable": {"thread_id": "thread-reanalisis-1"}}

    estado_1 = grafo.invoke({"texto_usuario": TEXTO, "modalidad_modelado": "CUS"}, config=cfg)
    assert estado_1["estado"] == "PENDIENTE_APROBACION"
    assert len(estado_1["inconsistencias"]) == 1

    decision = DecisionRevision(
        accion="regenerar_cus",
        modalidad_solicitada="CUS",
        respuestas_clarificacion={"0": "Se paga en cuotas y genera días de suspensión"},
        comentarios_analista="Actualizar requisitos con estas reglas",
    )
    estado_2 = grafo.invoke(Command(resume=decision.model_dump()), config=cfg)
    assert estado_2["estado"] == "PENDIENTE_APROBACION"
    assert len(estado_2["requisitos_funcionales"]) == 2
    assert estado_2["inconsistencias"] == []

    # Verificamos que SalidaRF fue llamado dos veces (inicial + re-análisis)
    rf_calls = [p for nombre, p in llamadas if nombre == "SalidaRF"]
    assert len(rf_calls) == 2
    assert "Se paga en cuotas" in rf_calls[1]


def test_req_01_reanalisis_sin_checkpoint_ejecuta_flujo_completo(tmp_path):
    def generar(esquema, instrucciones):
        if esquema is SalidaRF:
            if "ACLARACIONES DEL ANALISTA" in instrucciones:
                return SalidaRF(requisitos=[_rf("RF-01", "Pago en cuotas")])
            return SalidaRF(requisitos=[_rf("RF-01", "Pago único 1:1 por préstamo")])
        if esquema is SalidaRNF:
            return SalidaRNF(requisitos=[_rnf("RNF-01", "Tiempo de respuesta menor a 2s")])
        if esquema is SalidaInconsistencias:
            if "ACLARACIONES DEL ANALISTA" in instrucciones:
                return SalidaInconsistencias(inconsistencias=[])
            return SalidaInconsistencias(
                inconsistencias=[
                    Inconsistencia(
                        tipo="ambigüedad",
                        severidad="Alta",
                        descripcion="Deuda 1:1",
                        pregunta_clarificacion="¿Cuotas?",
                    )
                ]
            )
        return SalidaCasosUso(
            casos_uso=[
                CasoUso(
                    id="CUS-01",
                    nombre="Gestionar deuda",
                    actor_principal="Alumno",
                    precondiciones=["Préstamo activo"],
                    flujo_principal=["1. Pagar."],
                    flujos_alternativos=[],
                    postcondiciones=["Ok"],
                    rf_relacionados=["RF-01"],
                )
            ]
        )

    cliente = Mock()
    cliente.generar.side_effect = generar
    repo = RepositorioSQLite(f"sqlite:///{tmp_path / 'test.db'}")
    servicio = OrquestadorService(cliente=cliente, repositorio=repo, directorio_reportes=tmp_path / "rep")
    proyecto = servicio.crear_proyecto("Biblioteca")
    inicial = servicio.iniciar_analisis(proyecto.proyecto_id, "CUS", TEXTO)
    assert len(inicial.inconsistencias) == 1

    # Simulamos escenario sin checkpoint (checkpointer=None) forzando el fallback del servicio
    servicio_sin_cp = OrquestadorService(
        cliente=cliente,
        repositorio=repo,
        checkpointer=None,
        directorio_reportes=tmp_path / "rep",
    )
    reanalizado = servicio_sin_cp.enviar_revision(
        inicial.analisis_id,
        DecisionRevision(
            accion="regenerar_cus",
            modalidad_solicitada="CUS",
            respuestas_clarificacion={"0": "Pago en cuotas"},
            comentarios_analista="Aclarado",
        ),
    )
    assert reanalizado.requisitos_funcionales[0].descripcion == "Pago en cuotas"
    assert reanalizado.inconsistencias == []


def test_req_06_serde_seguro_sin_warnings_msgpack():
    cliente = Mock()

    def generar(esquema, _):
        if esquema is SalidaRF:
            return SalidaRF(requisitos=[_rf("RF-01", "Pago de deuda pendiente")])
        if esquema is SalidaRNF:
            return SalidaRNF(requisitos=[_rnf("RNF-01", "Tiempo de respuesta rápido")])
        if esquema is SalidaInconsistencias:
            return SalidaInconsistencias(inconsistencias=[])
        return SalidaCasosUso(
            casos_uso=[
                CasoUso(
                    id="CUS-01",
                    nombre="Pagar",
                    actor_principal="Alumno",
                    precondiciones=[],
                    flujo_principal=["1. Pagar"],
                    flujos_alternativos=[],
                    postcondiciones=[],
                    rf_relacionados=["RF-01"],
                )
            ]
        )

    cliente.generar_estructurado.side_effect = generar
    grafo = construir_grafo(cliente, checkpointer=InMemorySaver(serde=crear_serde_seguro()))
    with warnings.catch_warnings(record=True) as capturados:
        warnings.simplefilter("always")
        grafo.invoke(
            {"texto_usuario": TEXTO, "modalidad_modelado": "CUS"},
            config={"configurable": {"thread_id": "thread-sin-warnings"}},
        )
    mensajes_msgpack = [str(w.message) for w in capturados if "msgpack" in str(w.message).lower()]
    assert mensajes_msgpack == []
