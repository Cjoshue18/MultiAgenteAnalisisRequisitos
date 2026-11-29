# Spec 006: Interfaz Visual Interactiva del Analista de Requisitos

**Estado:** Aprobada  
**Constitución aplicable:** [constitution.md](../constitution.md)

---

## User Story

**COMO** analista de requisitos de software  
**QUIERO** operar proyectos, enviar nuevas solicitudes limpias, revisar/editar hallazgos, responder preguntas de clarificación, aprobar informes y descargar exportaciones desde una interfaz visual  
**PARA QUE** pueda ejecutar todo el ciclo de análisis e interacción humana (*Human-in-the-Loop*) sin usar consola ni herramientas técnicas.

---

## Requirements

- **REQ-01 (Gestión y selección de proyecto):** La interfaz debe permitir crear un proyecto (nombre obligatorio y descripción opcional) y seleccionar el proyecto activo antes de crear o consultar análisis.
- **REQ-02 (Vista limpia de nueva solicitud):** En la vista de creación de nueva solicitud, el usuario debe elegir modalidad fija (`CUS`, `HU` o `AMBOS`) con aviso de mayor demora para `AMBOS`, ingresar texto ($\ge 20$ caracteres) o adjuntar archivo (`.txt`, `.md`, `.pdf`), sin mostrar el selector ni el detalle de análisis previos debajo del formulario mientras redacta.
- **REQ-03 (Transición automática tras enviar):** Al completarse exitosamente el envío de una nueva solicitud, la interfaz debe cambiar automáticamente a la vista de panel/revisión mostrando el análisis recién creado seleccionado.
- **REQ-04 (Revisión humana HITL editable y protección de claves):** Cuando un análisis esté en `PENDIENTE_APROBACION`, la interfaz debe permitir editar descripciones de RF/RNF/CUS/HU, responder preguntas de clarificación, ingresar comentarios y ejecutar `Aprobar` o `Regenerar`; cuando esté `APROBADO`, toda edición debe quedar bloqueada en modo solo lectura.
- **REQ-05 (Historial, nuevas versiones y descarga multiformato):** La interfaz debe mostrar el historial del proyecto activo, permitir crear una nueva versión editable desde un análisis `APROBADO` y habilitar la descarga en `md`, `json`, `pdf` y `docx` únicamente cuando el análisis esté aprobado.
- **REQ-06 (Conexión y errores legibles):** Si el servicio backend no responde o devuelve un error (`4xx`/`409`), la interfaz debe mostrar el mensaje de error legible sin cerrarse abruptamente.

---

## Acceptance Scenarios

### Escenarios para REQ-01 y REQ-02
- **Escenario REQ-01.1 (Creación y selección de proyecto):**  
  **DADO** un entorno sin proyectos previos  
  **CUANDO** el usuario crea un proyecto con nombre válido  
  **ENTONCES** el proyecto queda disponible y seleccionado como proyecto activo.
- **Escenario REQ-02.1 (Vista limpia en Nueva Solicitud):**  
  **DADO** un proyecto con análisis previos en su historial  
  **CUANDO** el usuario navega a la vista de nueva solicitud  
  **ENTONCES** la interfaz oculta el selector de historial y el detalle de análisis previos debajo del formulario.

### Escenarios para REQ-03 y REQ-04
- **Escenario REQ-03.1 (Redirección al crear análisis):**  
  **DADO** un usuario en la vista de nueva solicitud que envía texto válido y modalidad `HU`  
  **CUANDO** el sistema termina de generar el borrador  
  **ENTONCES** la vista activa cambia al panel general mostrando ese análisis recién creado listo para revisión.
- **Escenario REQ-04.1 (Edición en pendiente y bloqueo en aprobado):**  
  **DADO** un análisis en `PENDIENTE_APROBACION`  
  **CUANDO** el usuario edita campos, responde preguntas y presiona aprobar  
  **ENTONCES** el análisis pasa a `APROBADO` y los campos de edición quedan deshabilitados.

### Escenarios para REQ-05 y REQ-06
- **Escenario REQ-05.1 (Versionado y descarga tras aprobar):**  
  **DADO** un análisis en estado `APROBADO`  
  **CUANDO** el usuario solicita preparar descarga en `md`, `json`, `pdf` o `docx` o crear nueva versión  
  **ENTONCES** habilita la descarga del archivo o crea la versión `v+1` en estado `PENDIENTE_APROBACION`.
- **Escenario REQ-06.1 (Error legible sin cierre):**  
  **DADO** un error de validación o desconexión del servicio  
  **CUANDO** se ejecuta la acción desde la interfaz  
  **ENTONCES** muestra el mensaje descriptivo del error de forma controlada.

---

## Out of Scope
- Autenticación visual de usuarios o gestión de permisos/roles.
- Edición colaborativa simultánea en tiempo real entre múltiples usuarios.

## Open Questions
Ninguna.
