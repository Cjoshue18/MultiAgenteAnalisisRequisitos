# Tasks 006: Interfaz Streamlit, Limpieza de Repo y Documentación

**Spec:** [spec.md](./spec.md) | **Plan:** [plan.md](./plan.md)

---

## Fase 1 — Dependencias y Limpieza (`chore(deps)`)
- [x] Agregar `"streamlit>=1.38.0"` en `repo/pyproject.toml` e instalarlo en Python 3.12.
- [x] Agregar `demo_reportes/` en `repo/.gitignore` y remover `demo_reportes/ANA-627E627A_v1.json` de Git.

---

## Fase 2 — Documentación y Orden en Raíz (`docs(readme)`)
- [x] Integrar sección **Ejecución Local (FastAPI + Streamlit)** (Modo Real + Modo Demo) en `repo/README.md`.
- [x] Eliminar `GUIA_EJECUCION_FINAL.md` de raíz y mover `RESULTADOS_VERIFICACION_2026-11-25.md` a `docs/verificacion_streamlit.md`.

---

## Fase 3 — Corrección UX y Pruebas TDD (`fix(ui)`)
- [x] **Test TDD (`REQ-02`, `REQ-03`):** Crear `tests/unit/test_ui_spec006.py` con:
  - `test_req_02_nuevo_analisis_oculta_detalle_e_historial`
  - `test_req_03_panel_e_historial_muestran_detalle_y_transicion_tras_envio`
- [x] **Implementación:** Extraer `src/ui/styles.py`, `src/ui/navigation.py` y actualizar `src/ui/app.py` (`debe_mostrar_detalle`, `aplicar_redireccion_nuevo_analisis`, redirección al crear análisis).
- [x] Ejecutar `pytest -v` y probar el flujo completo real en navegador (FastAPI + Streamlit con `.env`).
