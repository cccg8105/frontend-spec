# Comando: 03_create_requirement

> **Propósito:** Sintetizar las especificaciones en un requerimiento atómico en `docs/backlog/pending.md` con fronteras estrictas de archivos y scaffolding de pruebas.

## Instrucciones para el Agente:
1. Consulta `docs/backlog/versioning-strategy.md` para clasificar el impacto y el carril:
   - `MAJOR` / `MINOR` -> **Carril Completo**: exige `UF-*` (regla **"Enriquecer antes de crear"** desde `docs/functional/index.md`), revisión de tokens/referencias técnicas y **Detalle de Cambio** obligatorio (`--with-change-spec` en `fspec req:new`, creando `docs/backlog/changes/<REQ-ID>.md` desde `.spec/templates/_template_change_spec.md`).
   - `PATCH` -> **Carril Fast-Track**: permite `Referencia Funcional: N/A (PATCH / Fast-Track)` si no cambia rutas, props públicas ni contratos; si el fix descubre un estado borde o regla a11y faltante en un `UF-*` existente, pásalo con `--uf` para enriquecerlo. El flag `--with-change-spec` es opcional en `PATCH`.
2. Asigna un ID único `REQ-UI-[DOMINIO]-[NUMERO]` verificando `docs/backlog/pending.md` y `docs/backlog/changelog.md`. Todo `UF-*.md` creado o actualizado debe quedar vinculado a su `REQ-UI-*` bajo el milestone correspondiente (`fspec req:new ... --version v0.X.0 --with-change-spec` en `MAJOR`/`MINOR`).
3. Registra el bloque en `docs/backlog/pending.md` respetando el formato canónico:
   - `### [REQ-UI-DOMINIO-NNN] Título`
   - `Prioridad:` `P1` | `P2` | `P3`
   - `Tipo:` `Feature (MINOR)` | `Breaking (MAJOR)` | `Hotfix / Fix (PATCH - Fast-Track)`
   - `Versión Objetivo:` milestone activo o iteración planificada (ej. `v0.2.0`, `v0.3.0`)
   - `Referencia Funcional:` ruta real `docs/functional/user-flows/UF-*.md` o `N/A (PATCH / Fast-Track)`
   - `Referencia Técnica:` rutas reales en `docs/technical/` y `docs/design/`
   - `Detalle de Cambio:` ruta `docs/backlog/changes/REQ-UI-*.md` (obligatoria en `MAJOR`/`MINOR`, opcional en `PATCH`)
   - `Tokens Consumidos:` tokens semánticos autorizados
   - `Fronteras y Artefactos:` archivos exactos marcados `[NEW]`, `[MODIFY]` o `[DELETE]` + `Restricciones`
   - `Criterios de Aceptación:` casillas `- [ ]` verificables mediante tests automatizados.
4. **Sincronización y Validación de Trazabilidad:** Ejecuta `fspec sync` y `fspec check --strict-backlog` (o `fspec check`) para confirmar que ningún `UF-*.md` quede huérfano y que todo `Detalle de Cambio` exista en disco y tenga enlaces válidos.
5. **Scaffolding Spec-First o Diagnóstico `/diagnose`:**
   - En `MAJOR`/`MINOR`: completa la tabla de delta y plan táctico en `docs/backlog/changes/<REQ-ID>.md` y crea el esqueleto inicial en rojo basado en `.spec/templates/_template_ui_test.md` (y `.spec/templates/_template_e2e_test.md` para flujos críticos multi-paso o de autenticación) con anotaciones `@spec`, `@req` e `@invariant`.
   - En `PATCH` (Fast-Track): aplica `/diagnose` (reproducción determinista -> caso mínimo -> hipótesis de causa raíz -> test automatizado de regresión en rojo antes del fix).
6. **Gatekeeper:** Presenta el plan acotado (`/plan` en carril completo o resumen de diagnóstico y test de regresión en `PATCH`) y **detén la ejecución** hasta recibir aprobación explícita del usuario.
