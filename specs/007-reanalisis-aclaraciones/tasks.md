# Tasks 007: Re-análisis Completo con Aclaraciones, Protección Incremental y Redundancias

- [x] **T1 — Tests TDD (Fase Roja):** Crear `tests/unit/test_reanalisis_aclaraciones.py` cubriendo:
  - `test_req_04_inconsistencia_acepta_tipo_redundancia`
  - `test_req_02_consolidacion_incremental_respeta_actualizados_y_rescata_omitidos`
  - `test_req_01_reanalisis_sin_checkpoint_ejecuta_rf_rnf_inc_modelado_con_aclaraciones`
  - `test_req_01_grafo_regenerar_reenvia_a_rf_y_rnf_con_es_reanalisis`
  - `test_req_03_inconsistencias_recibe_respuestas_y_comentarios_en_prompt`
  - `test_req_06_serde_seguro_sin_warnings_msgpack`
- [x] **T2 — Contratos y Estado:** Ampliar `Inconsistencia.tipo` con `"redundancia"` en `src/schemas/contracts.py` y agregar `es_reanalisis: bool` en `src/schemas/state.py`.
- [x] **T3 — Helpers y Agentes:** Implementar `formatear_contexto_reanalisis` y `consolidar_requisitos_incrementales` en `src/agents/common.py`; actualizar `functional_agent.py`, `nonfunctional_agent.py`, `inconsistency_agent.py` y `use_case_agent.py`.
- [x] **T4 — Grafo, Orquestador y Serde:** Actualizar `src/graph/workflow.py`, `src/services/orchestrator.py`, `src/api/app.py` y `src/api/demo.py` (incluyendo `crear_serde_seguro()` para REQ-06).
- [x] **T5 — Interfaz Streamlit:** Actualizar etiqueta del botón y mostrar `comentarios_analista` en estado `APROBADO` en `src/ui/app.py`.
- [x] **T6 — Verificación:** Ejecutar `pytest -v` (todos los tests en verde) y verificar que no haya regresiones ni warnings de `msgpack`.
