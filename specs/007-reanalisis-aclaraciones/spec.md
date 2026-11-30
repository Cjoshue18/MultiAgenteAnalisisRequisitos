# Spec 007: Re-análisis Completo con Aclaraciones, Protección Incremental y Redundancias

**Estado:** Aprobada  
**Constitución aplicable:** [constitution.md](../constitution.md)

---

## User Story

**COMO** analista de requisitos de software  
**QUIERO** que al responder las preguntas de inconsistencias, editar requisitos en las tablas y escribir comentarios del analista para luego re-analizar, el sistema re-evalúe todo el flujo multiagente (`RF || RNF` → `Inconsistencias` → `CUS/HU`) tomando en cuenta mis aclaraciones, respetando mis ediciones manuales, detectando requisitos duplicados y dejando que el Agente 3 decida si cada inconsistencia quedó realmente resuelta  
**PARA QUE** las respuestas y comentarios del analista tengan efecto real en requisitos, inconsistencias y modelado, y no queden solo como texto decorativo en el reporte final.

---

## Requirements

- **REQ-01 (Re-análisis completo con aclaraciones y comentarios):** Cuando el analista ejecuta la acción de re-análisis en estado `PENDIENTE_APROBACION`, el sistema debe re-ejecutar el flujo completo (`nodo_rf` || `nodo_rnf` → `nodo_inconsistencias` → `nodo_modelado`) entregando a los agentes el texto original del documento, los RF/RNF vigentes (incluyendo ediciones manuales del analista), las inconsistencias previas con sus `respuestas_clarificacion`, y `comentarios_analista`.
- **REQ-02 (Refinamiento incremental y protección de ediciones/IDs):** En modo re-análisis, los agentes de RF y RNF deben partir de los RF/RNF vigentes (ya actualizados con las ediciones manuales del analista) para ajustar o agregar únicamente lo derivado de las aclaraciones y comentarios. Tras la respuesta del LLM, una regla determinista debe:
  1. Conservar las actualizaciones devueltas por el LLM sobre IDs existentes (sin pisarlas con versiones viejas).
  2. Rescatar cualquier ID existente omitido accidentalmente por el LLM, salvo que exista una fusión/eliminación explícita derivada de una aclaración de redundancia.
- **REQ-03 (Evaluación real de inconsistencias por el Agente 3):** El Agente 3 (`nodo_inconsistencias`) no debe marcar inconsistencias como resueltas por el mero hecho de contener texto en `respuesta_analista`. Debe contrastar los RF/RNF actualizados contra las respuestas y comentarios previos para:
  1. Dejar de reportar únicamente las inconsistencias genuinamente resueltas.
  2. Mantener abiertas o repreguntar aquellas con respuestas vagas, insuficientes o evasivas.
  3. Reportar nuevas inconsistencias si las aclaraciones introducen nuevas ambigüedades, contradicciones o vacíos.
- **REQ-04 (Detección de requisitos duplicados / redundantes):** El esquema `Inconsistencia.tipo` debe soportar `"redundancia"` además de `"ambigüedad"`, `"contradicción"` y `"vacío"`. El Agente 3 debe detectar cuando dos o más RF o RNF se repiten o solapan funcionalmente y generar una pregunta de clarificación (por ejemplo, si deben fusionarse o mantenerse separados).
- **REQ-05 (Visibilidad en UI y continuidad de contrato):** La interfaz Streamlit debe etiquetar la acción de re-análisis como `"🔄 Re-analizar con aclaraciones"` (manteniendo el identificador interno `regenerar_cus` para compatibilidad con la API y el grafo), y en estado `APROBADO` debe mostrar en pantalla los `comentarios_analista` registrados además de incluirlos en los archivos exportados.
- **REQ-06 (Consola limpia sin warnings de serialización de LangGraph):** Al inicializar el checkpointer y ejecutar el grafo en entorno local/demo, se deben suprimir o configurar los avisos repetitivos de deserialización (`msgpack` / `strict`) de LangGraph para mantener la consola de FastAPI limpia durante demostraciones sin ocultar errores reales.

---

## Acceptance Scenarios

### Escenarios para REQ-01 y REQ-02
- **Escenario REQ-01.1 (Aclaraciones actualizan RF y CUS/HU):**  
  **DADO** un análisis en `PENDIENTE_APROBACION` donde el analista responde una inconsistencia agregando una regla de negocio nueva (ej. cuotas y días de suspensión) y deja comentarios en el textbox  
  **CUANDO** ejecuta `"🔄 Re-analizar con aclaraciones"`  
  **ENTONCES** los RF reflejan la nueva regla, el Agente 3 re-evalúa las inconsistencias y los CUS/HU se regeneran alineados con los RF actualizados.
- **Escenario REQ-02.1 (Respeto a ediciones manuales e IDs no perdidos):**  
  **DADO** un análisis donde el analista editó manualmente `RF-04` en la tabla y el LLM en el re-análisis devuelve `RF-01`, `RF-02`, `RF-04` (actualizado) y omite por descuido `RF-03`  
  **CUANDO** se aplica la consolidación incremental  
  **ENTONCES** se conserva el `RF-04` devuelto por el LLM (no se pisa con la versión previa) y se rescata `RF-03` de la base vigente para que no se pierda.

### Escenarios para REQ-03 y REQ-04
- **Escenario REQ-03.1 (Respuesta vacía o evasiva mantiene la inconsistencia):**  
  **DADO** una inconsistencia abierta cuya respuesta del analista es irrelevante o insuficiente  
  **CUANDO** el Agente 3 re-evalua el análisis  
  **ENTONCES** la inconsistencia permanece en la lista para que el analista la aclare correctamente.
- **Escenario REQ-03.2 (Respuesta clara resuelve y limpia la inconsistencia):**  
  **DADO** una inconsistencia aclarada de forma precisa y reflejada en los RF/RNF  
  **CUANDO** el Agente 3 re-evalua el análisis  
  **ENTONCES** esa inconsistencia deja de figurar como pendiente.
- **Escenario REQ-04.1 (Detección de RF repetidos):**  
  **DADO** un conjunto de RF donde dos requisitos describen exactamente la misma funcionalidad  
  **CUANDO** corre el Agente 3  
  **ENTONCES** registra una inconsistencia de tipo `"redundancia"` indicando los códigos afectados y una pregunta para confirmar si fusionarlos.

### Escenarios para REQ-05 y REQ-06
- **Escenario REQ-05.1 (Comentarios visibles en estado aprobado):**  
  **DADO** un análisis aprobado con `comentarios_analista` no vacíos  
  **CUANDO** se visualiza en Streamlit  
  **ENTONCES** la vista `APROBADO` muestra los comentarios del analista en pantalla además de exportarlos en MD/JSON/PDF/DOCX.
- **Escenario REQ-06.1 (Ejecución sin ruido de warnings en consola):**  
  **DADO** la ejecución de un análisis o re-análisis con el checkpointer de LangGraph  
  **CUANDO** se serializan o deserializan los modelos Pydantic en el estado del grafo  
  **ENTONCES** no se emiten warnings repetitivos de `msgpack` / `strict` en la consola manteniendo la salida limpia ante errores reales.

---

## Out of Scope
- Historial visual *diff* campo a campo entre iteraciones previas dentro de una misma versión (se mantiene la comparación entre versiones `v1`, `v2` ya existente).
- Bloqueo estricto de aprobación si existen inconsistencias pendientes (el analista conserva la decisión final HITL).

## Open Questions
Ninguna.
