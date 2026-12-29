<!-- FRONTEND-SPEC:START -->
# frontend-spec — Reglas Operativas para Claude Code

> Bloque gestionado por `frontend-spec`. Coexiste con otros bloques gestionados en este archivo (como `BACKEND-SPEC`). No edites dentro de `FRONTEND-SPEC:START` / `FRONTEND-SPEC:END`.

## 1. Regla de Oro (Gatekeeper de Dos Velocidades)
- **PROHIBIDO** modificar codigo fuente (`src/`, `app/`, `pages/`, `components/`) sin un requerimiento `REQ-UI-*` activo en `docs/backlog/pending.md` aprobado por el usuario.
- **Autonomia Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autonoma en cada punto de control.
- **Carril Completo (`MAJOR` / `MINOR`):** `1.` Entrevista (`/ui-grill`) -> `2.` Enriquecer/Crear `UF-*` + Matriz FSM (`ui-contracts-guidelines.md`) + tokens/tecnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/ui-plan` (Aprobacion). Usa `/ui-resolve` para implementar un requerimiento aprobado.
- **Fast-Track (`PATCH`):** `1.` Bloque compacto en `pending.md` + `fspec sync` (`Referencia Funcional: N/A (PATCH / Fast-Track)` o `--uf` si enriquece un `UF-*`) -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresion en rojo -> `3.` Confirmacion breve.

## 2. Arquitectura UI, Estado y Diseno Anti-AI Slop
- **Contexto Selectivo O(1):** Consulta `docs/functional/index.md`, `docs/design/index.md`, `docs/technical/index.md` y `graphify-out/` (si existe) antes de cargar archivos de codigo.
- **Estrategia de Entrevista:** En `/ui-grill` y `/ui-plan`, aplica *"Codigo, Tokens y Grafo primero, humano despues"* y formula de 2 a 4 decisiones por ronda mediante `AskUserQuestion` colocando la opcion `(Recommended)` primero.
- **Design Tokens Claro/Oscuro:** Cero valores CSS o colores hex quemados; consume exclusivamente `docs/design/tokens-and-themes.md`.
- **FSM, RFC 7807 e Idempotencia:** Exige `stateDiagram-v2` en vistas/organismos complejos, mapeo de errores RFC 7807 (`400`/`401`/`403`/`409`/`422`/`429`/`5xx`), `Idempotency-Key` en mutaciones criticas y handlers MSW deterministas.

## 3. Fronteras, Brownfield Just-In-Time y Cierre
- **Fronteras Estrictas:** Toca solo rutas listadas como `[NEW]`, `[MODIFY]` o `[DELETE]` en `docs/backlog/pending.md`. Trata `docs/backlog/audit-proposals.md` como solo lectura salvo promocion explicita.
- **Brownfield *Just-In-Time*:** Ante rutas marcadas en `Módulos / Rutas Legadas Detectadas`, documenta su flujo *As-Is* antes del cambio *To-Be*; usa `/ui-bootstrap` para onboarding inicial de repositorios existentes.
- **Seguridad y Dependabot (`gh` CLI):** Ante alertas de vulnerabilidades en paquetes, verifica `gh auth status`, diagnostica con `gh api "repos/{owner}/{repo}/dependabot/alerts?state=open"` (mas `gh pr list --author "app/dependabot"` y auditor local `npm/pnpm audit`). Tramita parches compatibles o `overrides` de lockfile por **Fast-Track (`PATCH`)** bajo `REQ-UI-SEC-*` y valida con `fspec check --security`; si exige un upgrade `MAJOR` con cambios en `src/`, escala a `/ui-plan`.
- **Tramo Comun de Ejecucion y Cierre (Pasos 7-12):**
  - `7.` Implementacion acotada a `Fronteras y Artefactos` (si el hook `PreToolUse` bloquea, registra o actualiza el `REQ-UI-*` y su version SemVer en `pending.md`; nunca evadas el hook).
  - `8.` Ejecuta pruebas (Vitest/Jest, typecheck, build, `axe-core`, Playwright cuando aplique) en bucle hasta 100% en verde (si fallan, vuelve al paso 7).
  - `9.` `/code-review` del diff + **Checklist `Pre-Resolve`** (enriquecer docs vivos funcionales `UF-*`, diseno `tokens-and-themes.md` y tecnicos impactados manteniendo `<= 3` filas en `## Historial de Revisiones`, o declarar `Sin impacto`) + marcar criterios `[x]` en `pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
  - `10.` Ejecuta `fspec sync && fspec check` (y `--security` si aplica). Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) esta disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no esta disponible, omitelo sin bloquear el cierre.
  - `11.` Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la version del hito).
  - `12.` Confirma `pending.md` limpio + archivado en `docs/backlog/changelog.md` (con validacion automatica del hook `Stop` al cerrar el turno).
- **CI/CD, Variables Publicas y Releases (`frontend-deploy`):** Para pipelines, variables publicas por ambiente (`.env.example` + `vars.*`, cero secretos en cliente), cache/CSP o tags de release, activa `.claude/skills/frontend-deploy/SKILL.md` (`PR -> CI (+ Preview)`, `main -> Staging`, `tag vX.Y.Z -> Produccion` y auditoria con `gh variable/secret list`).
<!-- FRONTEND-SPEC:END -->
