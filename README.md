# MultiAgenteAnalisisRequisitos

Sistema multiagente de apoyo a la ingeniería de requisitos que transforma descripciones textuales o documentos (`.txt`, `.md`, `.pdf`) en especificaciones estructuradas de **Requisitos Funcionales (RF)**, **Requisitos No Funcionales (ISO/IEC 25010)**, **Inconsistencias con preguntas de clarificación** y **Casos de Uso (CUS), Historias de Usuario (HU) o ambos (`AMBOS`)** según la modalidad elegida antes del envío (fija por corrida), con revisión y aprobación humana (*Human-in-the-Loop*).

---

## Flujo y Arquitectura (Streamlit + FastAPI + LangGraph)

```mermaid
flowchart TD
    UI["Interfaz de Usuario\n(Streamlit)"] -->|"HTTP REST"| API["API REST / Fachada\n(FastAPI + OrquestadorService)"]
    API --> In["Ingesta y Validación\n(Modo CUS/HU/AMBOS + directa o lotes)"]
    In -->|"Fork paralelo"| RF["Subagente 1:\nRequisitos Funcionales"]
    In -->|"Fork paralelo"| RNF["Subagente 2:\nRequisitos No Funcionales (ISO 25010)"]
    RF -->|"Join"| Inc["Subagente 3:\nInconsistencias y Preguntas"]
    RNF -->|"Join"| Inc
    Inc --> CUS["Subagente 4:\nModelador CUS / HU / AMBOS"]
    CUS --> HITL["Revisión Humana (HITL)\nEdición, respuestas y aprobación"]
    HITL -->|"Regenerar CUS/HU (opcional)"| CUS
    HITL -->|"Aprobar"| Out["Reporte Consolidado Inmutable\n(SQLite + MD / JSON / PDF / DOCX)"]
```

---

## Estructura Principal

- `src/schemas/`: Contratos Pydantic v2 y `GraphState` compartido (`SDD`).
- `src/services/`: Ingesta dual (`ingesta.py`), seguridad (`seguridad.py`), adaptadores LLM con fallback (`llm_client.py`), exportación (`exportador.py`), fachada (`orchestrator.py`) y cliente HTTP (`api_client.py`).
- `src/agents/`: Nodos especializados (`RF`, `RNF`, `Inconsistencias`, `Modelador CUS/HU`).
- `src/graph/`: Orquestación `StateGraph` con *checkpoints* e interrupción HITL (`workflow.py`).
- `src/persistence/`: Modelos ORM y repositorio SQLite con versionado e inmutabilidad (`models.py`, `repository.py`).
- `src/api/`: Endpoints REST en FastAPI (`app.py`, `schemas.py`) y servidor de demostración (`demo.py`).
- `src/ui/`: Interfaz visual en Streamlit (`app.py`, `navigation.py`, `styles.py`).
- `specs/`: Constitución del proyecto y especificaciones Spec Kit (`spec.md`, `plan.md`, `tasks.md`).
- `tests/unit/`: Suite TDD ejecutada con mocks locales (sin llamadas reales a APIs).

---

## Ejecución Local (FastAPI + Streamlit)

```bash
pip install -e ".[dev]"
```

### Modo Real (con `.env`)
1. Copia `.env.example` a `.env` y define al menos una API key (`GEMINI_API_KEY`, `GROQ_API_KEY` o `NVIDIA_API_KEY`).
2. Terminal 1 — API REST (`http://127.0.0.1:8000/docs`):
   ```bash
   uvicorn src.api.app:app --reload --port 8000
   ```
3. Terminal 2 — Interfaz Streamlit (`http://localhost:8501`):
   ```bash
   streamlit run src/ui/app.py
   ```

### Modo Demostración (sin API keys)
1. Terminal 1: `uvicorn src.api.demo:app --reload --port 8000`
2. Terminal 2: `streamlit run src/ui/app.py`

---

## Pruebas Locales

```bash
pytest -v
```
