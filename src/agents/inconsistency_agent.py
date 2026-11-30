import json
from src.agents.common import comprobar_texto, ejecutar_agente, formatear_contexto_reanalisis, serializar_elementos
from src.schemas.contracts import SalidaInconsistencias
from src.schemas.state import GraphState
from src.services.llm_client import ClienteEstructurado


def nodo_inconsistencias(state: GraphState, cliente: ClienteEstructurado) -> dict[str, object]:
    try:
        texto = comprobar_texto(state)
    except ValueError as exc:
        return {"errores": [str(exc)]}
    datos = {
        "rf": serializar_elementos(state.get("requisitos_funcionales") or []),
        "rnf": serializar_elementos(state.get("requisitos_no_funcionales") or []),
    }
    contexto = formatear_contexto_reanalisis(state)
    regla_evaluacion = (
        "Si hay aclaraciones previas, evalúa si realmente resuelven cada inconsistencia frente a los RF/RNF vigentes: "
        "elimina únicamente las resueltas, mantén abiertas o repregunta las respuestas vagas/insuficientes, y reporta nuevas si surgieron. "
        if contexto
        else ""
    )
    instrucciones = (
        "Revisa contradicciones, ambigüedades, vacíos reales y redundancias (RF o RNF repetidos o solapados entre sí, tipo='redundancia') "
        "comparando documento, RF y RNF. "
        + regla_evaluacion
        + "Describe evidencia, severidad y pregunta de clarificación concreta. "
        "No afirmes errores sin sustento.\nDOCUMENTO:\n"
        + texto
        + "\nSALIDAS:\n"
        + json.dumps(datos, ensure_ascii=False)
        + contexto
    )
    return ejecutar_agente(
        cliente,
        SalidaInconsistencias,
        instrucciones,
        "inconsistencias",
        "inconsistencias",
        nodo="nodo_inconsistencias",
    )
