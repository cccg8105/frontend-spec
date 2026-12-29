---
trigger: always_on
description: "Reglas obligatorias de frontend-spec para Antigravity (Dos Velocidades, FSM, tokens claro/oscuro, RFC 7807, Brownfield JIT y Graphify)."
---

<!-- FRONTEND-SPEC:START -->
# Reglas Operativas — frontend-spec (Antigravity)

> Este bloque es gestionado por `frontend-spec`. No modifiques manualmente el contenido entre marcadores `FRONTEND-SPEC:START` y `FRONTEND-SPEC:END`.

## 1. Gatekeeper de Dos Velocidades
- **PROHIBIDO** editar codigo fuente (`src/`, `app/`, `pages/`, `components/`) sin un `REQ-UI-*` activo en `docs/backlog/pending.md` aprobado por el usuario.
- **Autonomia Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autonoma en cada punto de control.
- **Carril Completo (`MAJOR` / `MINOR`):** `1.` Entrevista (`/grill-me`) -> `2.` Enriquecer/Crear `UF-*` + Matriz FSM (`ui-contracts-guidelines.md`) + tokens/tecnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo, `_template_ui_test.md` o `_template_e2e_test.md`) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/plan` (Aprobacion).
- **Fast-Track (`PATCH`):** Solo ajustes internos con tokens existentes, fixes de accesibilidad o bugs de estado local sin romper rutas, props ni contratos API. `1.` Bloque compacto en `pending.md` + `fspec sync` (`Referencia Funcional: N/A (PATCH / Fast-Track)` o `--uf` si enriquece un `UF-*`) -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresion en rojo -> `3.` Confirmacion breve.

## 2. Protocolo de Diseno, Contratos y Contexto O(1)
- **Contexto Selectivo O(1):** Lee unicamente `docs/functional/index.md`, `docs/design/index.md`, `docs/technical/index.md` y los artefactos implicados antes de disenar. Si existe `graphify-out/graph.json`, consulta dependencias antes de leer archivos completos.
- **Entrevista (`/grill-me`):** Aplica *"Codigo, Tokens y Grafo primero, humano despues"*. No preguntes al usuario datos observables en codigo, CSS o documentacion.
- **Design Tokens Simetricos:** Consume estrictamente tokens de `docs/design/tokens-and-themes.md` con simetria modo claro y oscuro. Prohibido usar valores CSS, colores hex o espaciados quemados.
- **FSM e Invariantes:** Componentes complejos y formularios multipaso exigen diagrama `stateDiagram-v2` e invariantes de concurrencia (prevencion de doble envio, preservacion de borrador, restauracion de foco).
- **Integracion HTTP y Mocks:** Mapea errores segun RFC 7807 (`application/problem+json`), exige cabecera `Idempotency-Key` en mutaciones criticas y manten handlers MSW alineados al contrato backend.

## 3. Fronteras, Brownfield Just-In-Time y Cierre
- **Fronteras Estrictas:** Toca unicamente archivos declarados `[NEW]`, `[MODIFY]` o `[DELETE]` en `docs/backlog/pending.md`. Trata `docs/backlog/audit-proposals.md` como solo lectura salvo promocion explicita a `REQ-UI-*`.
- **Brownfield *Just-In-Time*:** Si el cambio afecta una ruta en `Módulos / Rutas Legadas Detectadas` dentro de `docs/functional/index.md`, documenta primero su flujo *As-Is* antes de planificar la evolucion *To-Be*. Para adopcion inicial usa `.agents/skills/frontend-bootstrap/SKILL.md`.
- **Seguridad y Dependabot (`gh` CLI):** Ante alertas de vulnerabilidades en paquetes, verifica `gh auth status`, diagnostica con `gh api "repos/{owner}/{repo}/dependabot/alerts?state=open"` (mas `gh pr list --author "app/dependabot"` y auditor local `npm/pnpm audit`). Tramita parches compatibles o `overrides` de lockfile por **Fast-Track (`PATCH`)** bajo `REQ-UI-SEC-*` y valida con `fspec check --security`; si exige un upgrade `MAJOR` con cambios en `src/`, escala a planificacion (`/plan`).
- **Tramo Comun de Ejecucion y Cierre (Pasos 7-12):**
  - `7.` Implementacion acotada a `Fronteras y Artefactos` (si el hook `PreToolUse` bloquea, registra o actualiza el `REQ-UI-*` y su version SemVer en `pending.md`; nunca evadas el hook).
  - `8.` Ejecuta pruebas (Vitest/Jest, typecheck, build, `axe-core`, Playwright cuando aplique) en bucle hasta 100% en verde (si fallan, vuelve al paso 7).
  - `9.` `/code-review` del diff + **Checklist `Pre-Resolve`** (enriquecer docs vivos funcionales `UF-*`, diseno `tokens-and-themes.md` y tecnicos impactados manteniendo `<= 3` filas en `## Historial de Revisiones`, o declarar `Sin impacto`) + marcar criterios `[x]` en `pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
  - `10.` Ejecuta `fspec sync && fspec check` (y `--security` si aplica). Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) esta disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no esta disponible, omitelo sin bloquear el cierre.
  - `11.` Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la version del hito).
  - `12.` Confirma `pending.md` limpio + archivado en `docs/backlog/changelog.md` (con validacion automatica del hook `Stop` al cerrar el turno).
- **CI/CD, Variables Publicas y Releases (`frontend-deploy`):** Para pipelines (`.github/workflows/`), variables publicas por ambiente (`.env.example` + `vars.*`, cero secretos en cliente), cache/CSP o tags de release, activa `.agents/skills/frontend-deploy/SKILL.md` (`PR -> CI (+ Preview)`, `main -> Staging`, `tag vX.Y.Z -> Produccion` y auditoria con `gh variable/secret list`).
<!-- FRONTEND-SPEC:END -->
