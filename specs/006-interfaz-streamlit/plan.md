# Plan Técnico 006: Interfaz Streamlit, Limpieza de Repo y Documentación

**Spec de origen:** [spec.md](./spec.md) (Aprobada)  
**Constitución:** [constitution.md](../constitution.md)

---

## 1. Arquitectura y Cambios Técnicos
- **Dependencias y Limpieza (`pyproject.toml`, `.gitignore`):**
  - Declarar `"streamlit>=1.38.0"` en `pyproject.toml`.
  - Agregar `demo_reportes/` a `.gitignore` y eliminar `demo_reportes/ANA-627E627A_v1.json` del control de versiones.
- **Documentación (`README.md`, `docs/`):**
  - Integrar la guía de ejecución local (Modo Real con `.env` y Modo Demo sin API keys) en `README.md`.
  - Eliminar `GUIA_EJECUCION_FINAL.md` de raíz y mover `RESULTADOS_VERIFICACION_2026-11-25.md` a `docs/verificacion_streamlit.md`.
- **UI Streamlit (`src/ui/`):**
  - Extraer `ESTILOS` CSS a `src/ui/styles.py` para reducir el tamaño de `src/ui/app.py`.
  - Agregar helpers puros de navegación en `src/ui/app.py`:
    - `debe_mostrar_detalle(pagina: str, historial: list[dict]) -> bool`: retorna `False` cuando `pagina == "➕ Nuevo análisis"` y `True` en `🏠 Panel general` / `🕘 Historial` cuando hay historial.
    - Gestionar navegación con `st.session_state["pagina_activa"]` (sin `index` conflictivo en `st.radio`, usando `key="pagina_activa"`): al crear análisis exitoso en `➕ Nuevo análisis`, actualizar `st.session_state["analisis_id"] = nuevo["analisis_id"]` y `st.session_state["pagina_activa"] = "🏠 Panel general"` antes de `st.rerun()`.

---

## 2. Plan de Commits Progresivos ($\le 300$ líneas por commit, 1 dominio)
1. **`docs(specs): formalizar spec 006, plan y tareas tdd de interfaz streamlit`** (`specs/006-interfaz-streamlit/*`).
2. **`chore(deps): declarar streamlit en pyproject y limpiar residuos en git`** (`pyproject.toml`, `.gitignore`, eliminar `demo_reportes/ANA-627E627A_v1.json`).
3. **`docs(readme): integrar guia de ejecucion local y mover bitacora a docs`** (`README.md`, eliminar `GUIA_EJECUCION_FINAL.md`, mover a `docs/verificacion_streamlit.md`).
4. **`fix(ui): aislar pestaña nuevo analisis, redirigir tras envio y extraer estilos`** (`src/ui/styles.py`, `src/ui/app.py`, `tests/unit/test_ui_spec006.py`).
