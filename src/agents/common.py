import json
import logging
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from typing import Any, TypeVar
from pydantic import BaseModel
from src.schemas.contracts import TrazaEjecucion
from src.schemas.state import GraphState
from src.services.llm_client import ClienteEstructurado, invocar_cliente_estructurado

logger = logging.getLogger(__name__)
MAX_REINTENTOS = 2
TIMEOUT_DIRECTA_S = 15.0
TIMEOUT_LOTES_S = 30.0
T = TypeVar("T", bound=BaseModel)


def _ahora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def comprobar_texto(state: GraphState) -> str:
    texto = (state.get("texto_usuario") or "").strip()
    if len(texto) < 20:
        raise ValueError("La descripción debe contener al menos 20 caracteres")
    return texto


def serializar_elementos(elementos: Sequence[BaseModel | dict[str, Any]]) -> list[dict[str, Any]]:
    """Convierte modelos Pydantic o diccionarios de checkpoint a dict plano."""
    return [e.model_dump() if isinstance(e, BaseModel) else dict(e) for e in elementos]


def _extraer_id(item: BaseModel | dict[str, Any]) -> str:
    return getattr(item, "id", "") if isinstance(item, BaseModel) else str(item.get("id", ""))


def consolidar_requisitos_incrementales(
    vigentes: Sequence[T],
    generados: Sequence[T],
) -> list[T]:
    """Conserva actualizaciones del LLM sobre IDs existentes y rescata IDs omitidos accidentalmente."""
    por_id_generados = {_extraer_id(item): item for item in generados if _extraer_id(item)}
    resultado: list[T] = []
    vistos: set[str] = set()
    for base in vigentes:
        codigo = _extraer_id(base)
        if not codigo:
            continue
        resultado.append(por_id_generados.get(codigo, base))
        vistos.add(codigo)
    for item in generados:
        codigo = _extraer_id(item)
        if codigo and codigo not in vistos:
            resultado.append(item)
            vistos.add(codigo)
        elif not codigo:
            resultado.append(item)
    return resultado


def formatear_contexto_reanalisis(state: GraphState) -> str:
    """Formatea respuestas a inconsistencias y comentarios del analista para prompts de re-análisis."""
    inconsistencias = serializar_elementos(state.get("inconsistencias") or [])
    respuestas = state.get("respuestas_clarificacion") or {}
    comentarios = (state.get("comentarios_analista") or "").strip()

    pares: list[dict[str, Any]] = []
    for idx, inc in enumerate(inconsistencias):
        resp = inc.get("respuesta_analista") or respuestas.get(str(idx)) or respuestas.get(f"INC-{idx + 1}")
        pares.append(
            {
                "indice": idx,
                "tipo": inc.get("tipo"),
                "descripcion": inc.get("descripcion"),
                "pregunta": inc.get("pregunta_clarificacion"),
                "respuesta_analista": resp or "",
            }
        )

    if not pares and not respuestas and not comentarios:
        return ""

    bloque = {
        "inconsistencias_y_respuestas": pares,
        "respuestas_directas": respuestas,
        "comentarios_analista": comentarios,
    }
    return "\nACLARACIONES DEL ANALISTA:\n" + json.dumps(bloque, ensure_ascii=False)


def _ejecutar_con_reintentos(
    cliente: ClienteEstructurado,
    esquema: type[T],
    instrucciones: str,
    nodo: str,
    max_reintentos: int = MAX_REINTENTOS,
    timeout_s: float | None = TIMEOUT_DIRECTA_S,
) -> tuple[T | None, list[TrazaEjecucion], Exception | None]:
    trazas: list[TrazaEjecucion] = []
    ultimo_error: Exception | None = None
    for intento in range(max_reintentos + 1):
        inicio = _ahora_iso()
        try:
            resultado = invocar_cliente_estructurado(cliente, esquema, instrucciones, timeout_s=timeout_s)
            salida = esquema.model_validate(resultado)
            trazas.append(
                TrazaEjecucion(nodo=nodo, estado="COMPLETADO", inicio_iso=inicio, fin_iso=_ahora_iso(), detalle="OK")
            )
            return salida, trazas, None
        except Exception as exc:
            ultimo_error = exc
            estado_traza = "REINTENTO" if intento < max_reintentos else "FALLIDO"
            logger.warning("Fallo intento %d en %s: %s", intento + 1, nodo, exc)
            trazas.append(
                TrazaEjecucion(
                    nodo=nodo,
                    estado=estado_traza,
                    inicio_iso=inicio,
                    fin_iso=_ahora_iso(),
                    detalle=f"{type(exc).__name__}: {exc}",
                )
            )
    return None, trazas, ultimo_error


def ejecutar_agente(
    cliente: ClienteEstructurado,
    esquema: type[T],
    instrucciones: str,
    clave: str,
    atributo: str,
    nodo: str | None = None,
    timeout_s: float | None = TIMEOUT_DIRECTA_S,
) -> dict[str, object]:
    nombre_nodo = nodo or clave
    salida, trazas, exc = _ejecutar_con_reintentos(
        cliente,
        esquema,
        instrucciones,
        nombre_nodo,
        timeout_s=timeout_s,
    )
    if exc is not None or salida is None:
        return {"errores": [f"{clave}: {type(exc).__name__}: {exc}"], "trazas": trazas}
    return {clave: getattr(salida, atributo), "trazas": trazas}


def extraer_por_lotes(
    state: GraphState,
    cliente: ClienteEstructurado,
    esquema: type[T],
    atributo: str,
    clave: str,
    prefijo: str,
    constructor_instrucciones: Callable[[str], str],
    clave_dedup: Callable[[Any], tuple[str, ...]],
    nodo: str,
) -> dict[str, object]:
    """Ejecuta extracción en pasada directa o por lotes consolidando sin duplicados."""
    try:
        texto = comprobar_texto(state)
    except ValueError as exc:
        return {"errores": [str(exc)]}

    fragmentos = state.get("fragmentos") or [texto]
    es_lotes = len(fragmentos) > 1 or state.get("estrategia_ingesta") == "lotes"
    timeout_s = TIMEOUT_LOTES_S if es_lotes else TIMEOUT_DIRECTA_S

    if len(fragmentos) == 1:
        return ejecutar_agente(
            cliente,
            esquema,
            constructor_instrucciones(fragmentos[0]),
            clave,
            atributo,
            nodo=nodo,
            timeout_s=timeout_s,
        )

    acumulados: list[Any] = []
    vistas: set[tuple[str, ...]] = set()
    trazas_totales: list[TrazaEjecucion] = []
    for lote in fragmentos:
        salida, trazas, exc = _ejecutar_con_reintentos(
            cliente,
            esquema,
            constructor_instrucciones(lote),
            nodo,
            timeout_s=timeout_s,
        )
        trazas_totales.extend(trazas)
        if exc is not None or salida is None:
            return {"errores": [f"{clave}: {type(exc).__name__}: {exc}"], "trazas": trazas_totales}
        for item in getattr(salida, atributo):
            huella = clave_dedup(item)
            if huella not in vistas:
                vistas.add(huella)
                acumulados.append(item.model_copy(update={"id": f"{prefijo}-{len(acumulados) + 1:02d}"}))
    return {clave: acumulados, "trazas": trazas_totales}


def ejecutar_refinamiento_incremental(
    state: GraphState,
    cliente: ClienteEstructurado,
    esquema: type[T],
    atributo: str,
    clave: str,
    constructor_instrucciones: Callable[[str], str],
    nodo: str,
) -> dict[str, object]:
    """Refina requisitos vigentes con aclaraciones del analista protegiendo IDs existentes."""
    try:
        texto = comprobar_texto(state)
    except ValueError as exc:
        return {"errores": [str(exc)]}

    vigentes = state.get(clave) or []
    contexto = formatear_contexto_reanalisis(state)
    instrucciones = (
        constructor_instrucciones(texto)
        + "\nMODO RE-ANÁLISIS INCREMENTAL: Parte de los requisitos vigentes (que ya incluyen ediciones manuales del analista). "
        + "Conserva sus IDs intactos y modifica o agrega únicamente lo derivado de las aclaraciones.\n"
        + "REQUISITOS VIGENTES:\n"
        + json.dumps(serializar_elementos(vigentes), ensure_ascii=False)
        + contexto
    )
    res = ejecutar_agente(cliente, esquema, instrucciones, clave, atributo, nodo=nodo, timeout_s=TIMEOUT_LOTES_S)
    if clave in res:
        res[clave] = consolidar_requisitos_incrementales(vigentes, res[clave])  # type: ignore[arg-type]
    return res
