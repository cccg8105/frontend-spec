---
name: frontend-spec
description: "Orquestador completo del ciclo de vida frontend Spec-Driven bajo Dos Velocidades (MAJOR/MINOR con flujos UX, tokens y FSM vs PATCH Fast-Track) con soporte multi-ecosistema."
---

# frontend-spec Skill

Esta skill gobierna el ciclo completo de ingeniería frontend asistida por agentes IA bajo **`frontend-spec`**, garantizando diseño intencional Anti-AI Slop, trazabilidad contractual, accesibilidad WCAG AA y verificación multi-nivel.

## Regla de Oro (Gatekeeper de Dos Velocidades)
**PROHIBIDO** modificar código fuente (`src/`, `app/`, `pages/`, `components/`) sin un `REQ-UI-*` activo en `docs/backlog/pending.md` aprobado por el usuario.

| Impacto (`versioning-strategy.md`) | Carril | Ceremonia Mínima Exigida |
| :--- | :--- | :--- |
| **`MAJOR` / `MINOR`** (Nuevas vistas, rutas, componentes complejos o cambio de tokens) | **Carril Completo** | {{HARNESS_INTERVIEW_TRIGGER}} -> Enriquecer o crear Flujo UX (`UF-*`) + Matriz FSM (`ui-contracts-guidelines.md`) -> Tokens/Rutas/Componentes/Estado -> Detalle de Cambio (`--with-change-spec`) + Test *Spec-First* (`_template_ui_test.md` / `_template_e2e_test.md`) -> `pending.md` -> Gatekeeper `/plan`. |
| **`PATCH`** (Ajuste cosmético con tokens existentes, fix a11y, bug local o remediación Dependabot compatible sin romper rutas/props/API) | **Fast-Track** | `Referencia Funcional: N/A (PATCH / Fast-Track)` o `--uf` para enriquecer un `UF-*` existente si el fix revela un estado borde o regla a11y faltante. Bloque compacto en `pending.md` (`REQ-UI-SEC-*` si es seguridad, `--with-change-spec` opcional) -> `/diagnose` (o `gh` + auditor local) + test de regresión en rojo -> confirmación breve -> fix mínimo. |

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
5. **Fronteras Estrictas, Trazabilidad por Iteración y Solo Lectura de Auditoría:** Toca exclusivamente archivos declarados `[NEW]`/`[MODIFY]`/`[DELETE]` en `pending.md`. Todo `UF-*.md` activo debe quedar vinculado a su `REQ-UI-*` en `docs/backlog/pending.md` agrupado por `Versión Objetivo` (`v0.2.0` MVP, `v0.3.0`+ siguientes iteraciones) mediante `fspec req:new ... --version v0.X.0 --with-change-spec` (en `MAJOR`/`MINOR`), sincronizado con `fspec sync` y validado con `fspec check --strict-backlog`. Trata `docs/backlog/audit-proposals.md` como solo lectura salvo promoción explícita.
6. **Expansión Progresiva Brownfield:** Si el cambio toca una ruta/módulo en `Módulos / Rutas Legadas Detectadas` dentro de `docs/functional/index.md`, documenta primero su flujo *As-Is* antes de planificar la evolución *To-Be*.
7. **Verificación, Seguridad (`gh`) y Cierre Pre-Resolve:** Ejecuta tests unitarios (`axe-core`) y Playwright E2E + viewports cuando aplique, diagnostica alertas de Dependabot vía `gh api "repos/{owner}/{repo}/dependabot/alerts?state=open"` y `fspec check --security` cuando haya cambios en dependencias (escalando upgrades `MAJOR` con impacto en `src/` a `/plan`), realiza `/code-review` del diff, actualiza índices y al ejecutar `fspec resolve` atiende el **Checklist Pre-Resolve** confirmando o enriqueciendo los **Documentos Vivos Funcionales (`UF-*`)** y las **Referencias Técnicas** impactadas (`tokens-and-themes.md`, `component-hierarchy.md`, `routing-and-rendering.md`, `data-fetching-and-state.md`, `tech-stack.md` y `deployment-strategy.md` cuando aplique, manteniendo `## Historial de Revisiones` <= 3 filas) o declara `Sin impacto tecnico/diseno` (el enlace `- **Detalle de Cambio:**` se conserva en `changelog.md`), y ejecuta `graphify update` respetando `.graphifyignore`.
