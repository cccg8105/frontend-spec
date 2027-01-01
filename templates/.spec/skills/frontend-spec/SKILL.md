---
name: frontend-spec
description: "Orquestador completo del ciclo de vida frontend Spec-Driven bajo Dos Velocidades (MAJOR/MINOR con flujos UX, tokens y FSM vs PATCH Fast-Track) con soporte multi-ecosistema."
---

# frontend-spec Skill

Esta skill gobierna el ciclo completo de ingeniería frontend asistida por agentes IA bajo **`frontend-spec`**, garantizando diseño intencional Anti-AI Slop, trazabilidad contractual, accesibilidad WCAG AA y verificación multi-nivel.

## Regla de Oro (Gatekeeper de Dos Velocidades)
**PROHIBIDO** modificar código fuente (`src/`, `app/`, `pages/`, `components/`) sin un `REQ-UI-*` activo en `docs/backlog/pending.md` aprobado por el usuario.
**Autonomía Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autónoma en cada punto de control.

| Impacto (`versioning-strategy.md`) | Carril | Ceremonia Mínima Exigida |
| :--- | :--- | :--- |
| **`MAJOR` / `MINOR`** (Nuevas vistas, rutas, componentes complejos o cambio de tokens) | **Carril Completo** | `1.` {{HARNESS_INTERVIEW_TRIGGER}} -> `2.` Enriquecer o crear `UF-*` + Matriz FSM (`ui-contracts-guidelines.md`) + tokens/técnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo, `_template_ui_test.md` / `_template_e2e_test.md`) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/plan` (Aprobación). |
| **`PATCH`** (Ajuste cosmético con tokens existentes, fix a11y, bug local o remediación Dependabot compatible sin romper rutas/props/API) | **Fast-Track** | `1.` Bloque compacto en `pending.md` + `fspec sync` (`Referencia Funcional: N/A (PATCH / Fast-Track)` o `--uf` para enriquecer un `UF-*` existente; `REQ-UI-SEC-*` si es seguridad; `--with-change-spec` opcional) -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresión en rojo -> `3.` Confirmación breve. |

## Protocolo Operativo Estándar
1. **Contexto Selectivo O(1) y Modelo de 3 Capas:** Consulta únicamente `docs/functional/index.md`, `docs/design/index.md` y `docs/technical/index.md` para cargar solo los archivos implicados (**Capa 1: Documentos Vivos**). **Capa 2** es el backlog (`pending.md` / `changelog.md`) y **Capa 3** es el Detalle de Cambio (`docs/backlog/changes/<REQ-ID>.md`). Si existe `graphify-out/`, consulta dependencias antes de diseñar.
2. **Aclaración Preventiva ({{HARNESS_INTERVIEW_TRIGGER}}) y Regla "Enriquecer antes de crear":** Aplica *"Código y Tokens primero, humano después"*. Despeja ambigüedades antes de especificar ({{HARNESS_QUESTION_STRATEGY}}). Antes de crear un nuevo `UF-*`, verifica en `docs/functional/index.md` si ya existe un flujo para esa ruta/capacidad y enriquécelo actualizando `## Historial de Revisiones` (máx. **3 filas**).
3. **Blueprints Obligatorios (`.spec/templates/`):**
   - Flujo UX: `_template_user_flow.md` (con estado `Loading`, `Empty`, `Error` y foco).
   - Detalle de Cambio (Capa 3): `_template_change_spec.md` (delta a Documentos Vivos, diseño táctico y plan de pruebas).
   - Complejidad UI: `ui-contracts-guidelines.md` (determina si FSM `stateDiagram-v2` e invariantes son obligatorios).
   - Tokens y Estética: `design-guidelines.md` y `_template_design_tokens.md` (simetría claro/oscuro, cero valores CSS quemados).
   - Técnico: `_template_ui_component.md`, `_template_routing.md`, `_template_state_contracts.md` (RFC 7807, `Idempotency-Key`, MSW), `_template_tech_stack.md` (Web Vitals, XSS/CSP), `_template_deployment.md`.
4. **Historial Rolling Window:** Mantén máximo **3 filas** en `## Historial de Revisiones` de cada documento.
5. **Fronteras Estrictas, Trazabilidad por Iteración y Solo Lectura de Auditoría:** Toca exclusivamente archivos declarados `[NEW]`/`[MODIFY]`/`[DELETE]` en `pending.md` o `docs/backlog/items/<REQ-ID>.md`. Todo `UF-*.md` activo debe quedar vinculado a su `REQ-UI-*` en `docs/backlog/pending.md` (`single-file`) o `docs/backlog/items/<REQ-ID>.md` (`--per-file` / `--multi-file`, o `backlog.mode: multi-file` en `.spec/config.yaml`) agrupado por `Versión Objetivo` (`v0.2.0` MVP, `v0.3.0`+ siguientes iteraciones) mediante `fspec req:new ... --version v0.X.0 --with-change-spec` (en `MAJOR`/`MINOR`), seguido de `fspec sync && fspec check` (y `--strict-backlog` cuando aplique). El bloque `<!-- SYNC:ITEMS:START/END -->` en `pending.md` consolida ítems inline y `items/*.md` por `## Milestone vX.Y.Z` (SemVer ascendente) calculando el impacto máximo (`MAJOR > MINOR > PATCH`) para determinar el siguiente bump SemVer. Trata `docs/backlog/audit-proposals.md` como solo lectura salvo promoción explícita.
6. **Expansión Progresiva Brownfield:** Si el cambio toca una ruta/módulo en `Módulos / Rutas Legadas Detectadas` dentro de `docs/functional/index.md`, documenta primero su flujo *As-Is* antes de planificar la evolución *To-Be*.
7. **Tramo Común de Ejecución y Cierre (Pasos 7-12):**
   - `7.` Implementación acotada a `Fronteras y Artefactos` (si el hook `PreToolUse` bloquea, registra o actualiza el `REQ-UI-*` y su versión SemVer en `pending.md`; nunca evadas el hook).
   - `8.` Ejecuta pruebas (Vitest/Jest, typecheck, build, `axe-core`, Playwright cuando aplique) en bucle hasta 100% en verde (si fallan, vuelve al paso 7).
   - `9.` Ejecuta `/code-review` del diff, atiende el **Checklist `Pre-Resolve`** (enriquecer docs vivos funcionales `UF-*`, diseño `tokens-and-themes.md` y técnicos impactados — `component-hierarchy.md`, `routing-and-rendering.md`, `data-fetching-and-state.md`, `tech-stack.md`, `deployment-strategy.md` — manteniendo `<= 3` filas en `## Historial de Revisiones`, o declarar `Sin impacto`), y marca criterios `[x]` en `pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
   - `10.` Ejecuta `fspec sync && fspec check` (y `--security` / diagnóstico `gh api "repos/{owner}/{repo}/dependabot/alerts?state=open"` si aplica, escalando upgrades `MAJOR` con impacto en `src/` a `/plan`). Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) está disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no está disponible, omítelo sin bloquear el cierre.
   - `11.` Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la versión del hito).
   - `12.` Confirma `pending.md` limpio y archivado en `docs/backlog/changelog.md` (conservando el enlace `- **Detalle de Cambio:**`), con validación automática del hook `Stop` al cerrar el turno.
