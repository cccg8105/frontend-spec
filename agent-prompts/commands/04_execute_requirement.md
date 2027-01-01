# Comando: 04_execute_requirement

> **Propósito:** Ejecutar la implementación aprobada dentro de sus fronteras autorizadas aplicando diseño Anti-AI Slop, contratos FSM y verificación multi-nivel.

**Autonomía Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autónoma en cada punto de control.

## Flujo Completo de Referencia
- **Carril Completo (`MAJOR` / `MINOR`):** `1.` Entrevista -> `2.` Enriquecer/Crear `UF-*` + tokens/técnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/plan` (Aprobación).
- **Carril Fast-Track (`PATCH`):** `1.` Bloque compacto en `pending.md` + `fspec sync` -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresión en rojo -> `3.` Confirmación breve.

## Instrucciones del Tramo Común de Ejecución y Cierre (Pasos 7-12):
Lee únicamente el bloque `REQ-UI-*` activo en `docs/backlog/pending.md`, su `Detalle de Cambio` (`docs/backlog/changes/<REQ-ID>.md`, si existe) y los Documentos Vivos referenciados.

- **Paso 7 — Implementación acotada a `Fronteras y Artefactos`:**
  - Si el requerimiento involucra múltiples archivos, implementa primero tipos/contratos, esquemas de validación y handlers MSW antes que los componentes visuales dependientes.
  - Modifica **únicamente** los archivos listados en `Fronteras y Artefactos`. Si el hook `PreToolUse` bloquea una edición, registra o actualiza el `REQ-UI-*` y su versión SemVer en `pending.md`; nunca evadas el hook.
  - Aplica `.spec/templates/design-guidelines.md` (paleta restringida de `tokens-and-themes.md`, cero valores CSS quemados, tipografía intencional, simetría claro/oscuro, `prefers-reduced-motion`).
  - Implementa todos los estados interactivos (`hover`, `active`, `focus-visible`, `disabled`, `loading`, `empty`, `error`) e invariantes FSM (`NoDoubleSubmit`, `PreserveDraftOnError`, `FocusRestoration`).
- **Paso 8 — Pruebas en bucle hasta 100% en verde:**
  - Ejecuta pruebas unitarias/componente (Vitest/Jest, typecheck, build, `axe-core`) y Playwright E2E (`@axe-core/playwright`, modo oscuro, viewports `390x844`, `768x1024`, `1280x800` sin `overflow-x` cuando aplique) en bucle hasta lograr 100% en verde. Si alguna falla, vuelve al paso 7.
- **Paso 9 — `/code-review` + Checklist `Pre-Resolve` + criterios `[x]`:**
  - Ejecuta `/code-review` del diff comprobando ausencia de CSS quemado, code smells, fugas de estado servidor a stores globales o XSS.
  - Atiende el **Checklist `Pre-Resolve`**: enriquece o confirma los documentos vivos funcionales (`UF-*`, incluso en `PATCH` si se descubrieron estados borde o reglas a11y faltantes), de diseño (`docs/design/tokens-and-themes.md`) y técnicos impactados (`component-hierarchy.md`, `routing-and-rendering.md`, `data-fetching-and-state.md`, `tech-stack.md`, `deployment-strategy.md`) manteniendo `<= 3` filas en `## Historial de Revisiones`, o declara `Sin impacto`.
  - Marca los criterios `[x]` en `docs/backlog/pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
- **Paso 10 — `fspec sync && fspec check` + Graphify condicional:**
  - Ejecuta `fspec sync && fspec check` (y `--security` si aplica).
  - Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) está disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no está disponible, omítelo sin bloquear el cierre.
- **Paso 11 — Resolución por CLI:**
  - Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la versión del hito).
- **Paso 12 — Confirmación de cierre y sugerencia de release:**
  - Confirma `pending.md` limpio y archivado en `docs/backlog/changelog.md` (el enlace `- **Detalle de Cambio:**` permanece archivado en `changelog.md`), con validación automática del hook `Stop` al cerrar el turno.
  - Si `fspec resolve` emite `[RELEASE-HINT]`, propón explícitamente al usuario crear el tag `vX.Y.Z` y el GitHub Release tras integrar los cambios en `main` (nunca crees ni hagas push de tags de forma silenciosa).
