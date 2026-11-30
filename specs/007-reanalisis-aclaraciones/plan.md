# Plan 007: Re-análisis Completo con Aclaraciones, Protección Incremental y Redundancias

**Spec asociada:** [spec.md](./spec.md)

## Arquitectura y Flujo de Datos

```
PENDIENTE_APROBACION (HITL)
   │  decision.accion == "regenerar_cus"
   │  (rf_editados, rnf_editados, respuestas_clarificacion, comentarios_analista)
   ▼
[GraphState: es_reanalisis=True]
   ├──► nodo_rf  (modo incremental sobre RF vigentes + aclaraciones)
   └──► nodo_rnf (modo incremental sobre RNF vigentes + aclaraciones)
          │  (consolidación determinista: conserva actualizaciones LLM y rescata IDs omitidos)
          ▼
     nodo_sincronizar
          ▼
     nodo_inconsistencias (evalúa resolución real vs RF/RNF + detecta "redundancia")
          ▼
     nodo_modelado (CUS/HU con RF actualizados + aclaraciones)
          ▼
     nodo_preparar_revision (es_reanalisis=False, estado=PENDIENTE_APROBACION)
```

## Cambios por Archivo

1. **Contratos y Estado (`src/schemas/contracts.py`, `src/schemas/state.py`):**
   - `Inconsistencia.tipo`: ampliar `Literal["ambigüedad", "contradicción", "vacío", "redundancia"]`.
   - `GraphState`: agregar `es_reanalisis: bool` (`total=False`).

2. **Utilidad compartida de refinamiento incremental (`src/agents/common.py`):**
   - `formatear_contexto_reanalisis(state)`: construye un bloque estructurado con las inconsistencias previas + `respuestas_clarificacion` + `comentarios_analista` (cuando existen).
   - `consolidar_requisitos_incrementales(vigentes, generados)`:
     - Acepta todo requisito cuyo `id` venga en `generados` (respetando ediciones del LLM).
     - Agrega nuevos IDs generados por el LLM.
     - Rescata de `vigentes` cualquier `id` que el LLM haya omitido por descuido, excepto si el analista solicitó fusionar/eliminar explícitamente en sus respuestas/comentarios (detección simple o lista vacía protegida).

3. **Agentes (`functional_agent.py`, `nonfunctional_agent.py`, `inconsistency_agent.py`, `use_case_agent.py`):**
   - `functional_agent.py` y `nonfunctional_agent.py`: si `state.get("es_reanalisis")` y existen requisitos vigentes (`requisitos_funcionales` / `requisitos_no_funcionales`), ejecutan una pasada incremental sobre la base vigente + aclaraciones + documento, y consolidan con `consolidar_requisitos_incrementales`.
   - `inconsistency_agent.py`: incluye `formatear_contexto_reanalisis(state)` en el prompt cuando existe, instruye explícitamente evaluar si las respuestas resuelven cada hallazgo previo (mantener abiertas las respuestas vagas/evasivas) y detectar requisitos repetidos/solapados como `"redundancia"`.
   - `use_case_agent.py`: incluye las aclaraciones y `comentarios_analista` en `_modelar_desde_rf` cuando están presentes.

4. **Grafo y Orquestador (`src/graph/workflow.py`, `src/services/orchestrator.py`):**
   - `workflow.py`:
     - `nodo_rf` y `nodo_rnf`: omiten `_ya_completo(...)` cuando `state.get("es_reanalisis")` es `True`.
     - `nodo_revision_humana`: cuando `decision.accion == "regenerar_cus"`, setea `es_reanalisis=True` y retorna `Command(update=updates, goto=["nodo_rf", "nodo_rnf"])`.
     - `nodo_preparar_revision`: resetea `es_reanalisis=False`.
   - `orchestrator.py` (`_aplicar_revision_sin_checkpoint`): cuando `decision.accion == "regenerar_cus"`, ejecuta `nodo_requisitos_funcionales`, `nodo_requisitos_no_funcionales`, `nodo_inconsistencias` y `nodo_modelado` sobre el estado actualizado con `es_reanalisis=True`.

5. **Silenciado de warnings LangGraph (`src/api/app.py`, `src/api/demo.py`, `src/graph/workflow.py`):**
   - Exportar helper `crear_serde_seguro()` usando `JsonPlusSerializer(allowed_msgpack_modules=True)` y usarlo en `SqliteSaver` (`src/api/app.py`) e `InMemorySaver` (`src/api/demo.py` y tests con checkpointer si aplica).

6. **Interfaz Streamlit (`src/ui/app.py`):**
   - Cambiar etiqueta del botón a `"🔄 Re-analizar con aclaraciones"`.
   - En estado `APROBADO`, mostrar una sección visible con `comentarios_analista` si existen (o indicar que fue aprobado sin comentarios).
