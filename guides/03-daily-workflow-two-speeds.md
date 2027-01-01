# Guía 03: Flujo de Trabajo Diario (Dos Velocidades y Multi-Harness)

Una vez inicializado el repositorio (Greenfield o Brownfield), todo cambio de código fuente se gobierna bajo el **Protocolo Conversacional Gatekeeper de Dos Velocidades**, respaldado automáticamente por `fspec check --staged`.

> **Regla de Oro:** Prohibido modificar código fuente (`src/`, `app/`, `pages/`, `components/`) sin un requerimiento `REQ-UI-*` activo en `docs/backlog/pending.md` aprobado explícitamente por el usuario. `docs/backlog/audit-proposals.md` es un buzón de solo lectura salvo promoción explícita con `--from-audit`.

---

## Modelo Documental de 3 Capas

`frontend-spec` separa la verdad viva del producto, el contrato operativo de cada iteración y el diseño táctico de cada cambio en tres capas acopladas:

```mermaid
flowchart LR
    L1["Capa 1: Documentos Vivos (docs/functional, design, technical)"] -->|"Referencia Funcional y Tecnica"| L2["Capa 2: Backlog y Fronteras (docs/backlog/pending.md y changelog.md)"]
    L2 -->|"--with-change-spec"| L3["Capa 3: Detalle de Cambio (docs/backlog/changes/REQ-UI-*.md)"]
    L3 -->|"Delta y Checklist Pre-Resolve"| L1
```

- **Regla "Enriquecer antes de crear":** Antes de abrir un `UF-*` nuevo, consulta `docs/functional/index.md`; si la ruta o capacidad ya existe, enriquece el `UF-*` actual y registra el ajuste en `## Historial de Revisiones` (Rolling Window `<= 3` filas).
- **Backlog `single-file` vs `--per-file` (`--multi-file`) y `SYNC:ITEMS`:** Por defecto `fspec req:new` escribe inline en `docs/backlog/pending.md` (`single-file`). Si trabajas con múltiples ramas o agentes concurrentes, usa `--per-file` (alias `--multi-file`, o configura `backlog.mode: multi-file` en `.spec/config.yaml`) para crear `docs/backlog/items/<REQ-ID>.md`. En ambos modos, `fspec sync` regenera el bloque `<!-- SYNC:ITEMS:START/END -->` en `pending.md` agrupando los ítems activos por `## Milestone vX.Y.Z` (SemVer ascendente) con el impacto máximo agregado (`MAJOR > MINOR > PATCH`), lo que determina el próximo bump SemVer al ejecutar `fspec resolve --bump`.
- **Detalle de Cambio (`--with-change-spec`):** Obligatorio en `MAJOR` y `MINOR` (`docs/backlog/changes/<REQ-ID>.md` desde `.spec/templates/_template_change_spec.md`), y opcional en `PATCH`. Su enlace `- **Detalle de Cambio:**` se preserva en `changelog.md` al resolver.

---

## Árbol de Decisión de Dos Velocidades (Flujo Autónomo de 12 Pasos)

El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autónoma en cada punto de control.

```mermaid
flowchart TD
    S["Solicitud de Cambio UI"] --> Q{"Impacto MAJOR / MINOR?"}
    Q -->|"Si (Carril Completo)"| F1["1. Entrevista (/ui-grill o /grill-me)"]
    F1 --> F2["2. Enriquecer o crear UF-* + Matriz FSM + tokens/tecnicos"]
    F2 --> F3["3. Registrar REQ-UI-* en pending.md (--with-change-spec)"]
    F3 --> F4["4. Pruebas Spec-First (en rojo)"]
    F4 --> F5["5. fspec sync && fspec check"]
    F5 --> F6["6. Gatekeeper /plan o /ui-plan (Aprobacion)"]
    F6 --> S7["7. Implementar en Fronteras y Artefactos (Hook PreToolUse activo)"]
    Q -->|"No (PATCH Fast-Track)"| P1["1. Bloque compacto en pending.md + fspec sync (con --uf opcional)"]
    P1 --> P2["2. /diagnose (o gh + auditor local) + test de regresion en rojo"]
    P2 --> P3["3. Confirmacion breve de archivos"]
    P3 --> S7
    S7 --> S8["8. Pruebas en bucle hasta 100% en verde"]
    S8 -->|"Fallo"| S7
    S8 -->|"Verde"| S9["9. /code-review + Checklist Pre-Resolve (<= 3 filas) + marcar [x]"]
    S9 --> S10["10. fspec sync && fspec check + graphify update condicional"]
    S10 --> S11["11. fspec resolve REQ-UI-ID (con --bump al cerrar hito)"]
    S11 --> S12["12. Confirmar pending.md limpio y archivado en changelog.md (Hook Stop)"]
```

*Nota sobre Graphify condicional (Paso 10):* Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) está disponible en el entorno, el agente ejecuta `graphify update` respetando `.graphifyignore`; si no está disponible, lo omite sin bloquear el cierre.

---

## 1. Carril Completo (`MAJOR` / `MINOR`)

Aplica para nuevas vistas, rutas, componentes complejos, cambios en el sistema de diseño o cambios de contrato frontend-backend:

1. **Entrevista Preventiva (`/ui-grill` o `/grill-me`):** El agente consulta los índices `docs/functional/index.md`, `docs/design/index.md` y `docs/technical/index.md` (y `graphify-out/` si existe) aplicando *Código y Tokens primero, humano después*. Solo pregunta decisiones de diseño o UX aún abiertas (estados `Loading`/`Empty`/`Error`, máquina de estados, guardias RBAC, responsive, foco).
2. **Flujo UX (`UF-*`, regla "Enriquecer antes de crear") y Matriz FSM:** Consulta `docs/functional/index.md`; si ya existe un flujo para la ruta/capacidad, **enriquecelo** manteniendo `## Historial de Revisiones` `<= 3` filas (Rolling Window). Solo crea un `docs/functional/user-flows/UF-[DOMINIO]-[NUM]-[slug].md` nuevo desde `.spec/templates/_template_user_flow.md` cuando el flujo sea nuevo, evaluando la Matriz Heurística FSM de `.spec/templates/ui-contracts-guidelines.md`.
3. **Diseño e Ingeniería Selectiva:** Actualiza únicamente los documentos impactados:
   - `docs/design/tokens-and-themes.md` (paleta claro/oscuro simétrica, contraste WCAG, mapeo CSS/Tailwind).
   - `docs/technical/component-hierarchy.md` (árbol atómico `CMP-*`, `Props`/Slots y FSM `stateDiagram-v2`).
   - `docs/technical/routing-and-rendering.md` (rutas, guardias RBAC, Error Boundaries, CSR/SSR/SSG).
   - `docs/technical/data-fetching-and-state.md` (estado servidor/URL, mapeo RFC 7807, `Idempotency-Key`, handlers MSW).
   - Sidecars opcionales `.spec/specs/*.json` validados contra `schemas/` si el proyecto utiliza validación estructurada JSON.
4. **Registro en Backlog, Detalle de Cambio (Capa 3) y Test *Spec-First*:** Registra el requerimiento vinculando el flujo funcional y generando `docs/backlog/changes/<REQ-ID>.md` con `--with-change-spec` (obligatorio en `MAJOR` y `MINOR`):
   ```bash
   fspec req:new "Tabla de analitica con exportacion CSV" --domain DASH --impact MINOR --uf docs/functional/user-flows/UF-DASH-001-analytics-datatable.md --with-change-spec
   ```
   El agente completa el delta en `docs/backlog/changes/<REQ-ID>.md`, prepara el plan de fronteras exactas (`[NEW]`, `[MODIFY]`, `[DELETE]`) y los tests iniciales (Vitest/Testing Library + `axe-core`, y Playwright E2E si el flujo es crítico). **La ejecución se detiene hasta tu aprobación (`/ui-plan` o `/plan`).**
5. **Implementación, Verificación, Checklist Pre-Resolve, Integración (`Staging`) y Release (`Producción`):** Tras implementar únicamente los archivos declarados y aprobar pruebas unitarias, a11y, E2E y `/code-review`, atiende el **Checklist Pre-Resolve** que imprime `fspec resolve` confirmando o enriqueciendo tanto los **Documentos Vivos Funcionales (`UF-*`)** como las **Referencias Técnicas y de Diseño** (`tokens-and-themes.md`, `component-hierarchy.md`, `routing-and-rendering.md`, `data-fetching-and-state.md`, `tech-stack.md` y `deployment-strategy.md` cuando aplique, manteniendo `## Historial de Revisiones` <= 3 filas) o declara `Sin impacto tecnico/diseno` (el enlace `- **Detalle de Cambio:**` permanece en `changelog.md`):
   ```bash
   fspec sync
   fspec check
   # Integración en main -> despliega a Staging (sin subir versión de package.json aún):
   fspec resolve REQ-UI-DASH-001

   # Promoción a Producción -> actualiza package.json y, si resolve emite [RELEASE-HINT],
   # el agente propone al usuario cortar el tag y GitHub Release tras integrar en main
   # (nunca crea ni hace push de tags de forma silenciosa):
   fspec resolve REQ-UI-DASH-001 --bump
   git tag -a v1.1.0 -m "Release v1.1.0"
   git push origin main --follow-tags
   gh release create v1.1.0 --generate-notes
   ```
   *(Cuando `fspec resolve` detecta que no quedan requerimientos activos en el hito o se ejecuta `--bump`, emite `[RELEASE-HINT] Hito vX.Y.Z listo para corte de release` con los comandos anteriores; el agente debe proponerlos al usuario tras el merge a `main` sin ejecutarlos silenciosamente. Para pipelines, sincronización de `.env.example` + GitHub Environments `vars.*`, cabeceras caché/CSP y pre-vuelo con `gh variable/secret list`, apoya la operación en la skill `frontend-deploy`).*

---

## 2. Carril Fast-Track (`PATCH` / Hotfix)

Aplica cuando corriges estilos usando tokens existentes, bugs de estado local o ajustes menores de accesibilidad sin alterar rutas públicas, props compartidas ni contratos de API:

1. Omite crear flujos `UF-*` nuevos. Registra un Micro-Spec compacto directamente en modo Fast-Track:
   ```bash
   fspec req:new "Corrige foco visible en selector de rango" --domain DASH --impact PATCH
   ```
   *(El CLI asigna automáticamente `Referencia Funcional: N/A (PATCH / Fast-Track)`. Si el fix descubre un estado borde o regla de accesibilidad faltante en un flujo existente, pasa `--uf docs/functional/user-flows/UF-*.md` para conservar la referencia y enriquecer ese `UF-*`; usa `--with-change-spec` opcionalmente si necesitas documentar un diagnóstico complejo).*
2. El agente aplica `/diagnose` (reproduce, aísla, formula hipótesis), escribe el test de regresión en rojo y solicita confirmación breve indicando los archivos exactos a modificar.
3. Tras verificar el fix en verde, confirma el **Checklist Pre-Resolve** (incluyendo el `UF-*` enriquecido si se pasó `--uf`):
   ```bash
   fspec check
   fspec resolve REQ-UI-DASH-002 --bump
   ```

---

## 3. Diagnóstico y Remediación de Vulnerabilidades (Dependabot y `gh` CLI)

Cuando GitHub Dependabot detecta paquetes vulnerables, el framework estandariza un flujo seguro para diagnosticar alertas reales en terminal sin romper la arquitectura ni saltar el Gatekeeper.

### Prerrequisito Obligatorio y Comandos de Diagnóstico

El usuario debe tener instalado y autenticado **GitHub CLI (`gh`)** (ver [Guía 04 — Prerrequisitos](04-cli-harnesses-and-contracts.md#1-instalación-y-actualización)). Con `gh` activo, el agente o el propio CLI ejecutan el pre-vuelo y extraen el diagnóstico estructurado:

```bash
# 1. Pre-vuelo de sesión y remoto
gh auth status
gh repo view --json nameWithOwner -q .nameWithOwner

# 2. Listar alertas abiertas de Dependabot (severidad, CVE/GHSA y first_patched_version)
gh api "repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=100"

# 3. Inspeccionar PRs abiertos por Dependabot y checks de CI
gh pr list --author "app/dependabot" --state open

# 4. Atajo automatizado desde el CLI de frontend-spec
fspec check --security
```

*(Si `gh` no está autenticado o no existe remoto en GitHub, el agente advierte del prerrequisito y recurre al auditor local del gestor de paquetes: `npm audit`, `pnpm audit` o `yarn npm audit`).*

### Tres Rutas de Decisión

1. **Ruta 1 — Parche SemVer compatible o dependencia transitiva (`PATCH` Fast-Track):**
   - `first_patched_version` pertenece al mismo rango mayor o puede fijarse mediante `overrides` / `resolutions` sin cambiar llamadas en `src/`.
   - Flujo del agente:
     ```bash
     fspec req:new "Remediacion Dependabot: actualizar vite a 5.4.11" --domain SEC --impact PATCH
     ```
     Declara `package.json` y el lockfile (`package-lock.json` / `pnpm-lock.yaml` / `yarn.lock`) en `Fronteras y Artefactos`, aplica el ajuste mínimo, valida que el auditor local quede en cero + suite de tests + `fspec check --security` y cierra con `fspec resolve REQ-UI-SEC-001 --bump`.
2. **Ruta 2 — Actualización `MAJOR` con *breaking changes* (`MINOR` / `MAJOR` Carril Completo):**
   - El parche exige saltar de versión mayor en una dependencia crítica (ej. framework, router, librerías UI) alterando archivos en `src/`, rutas o `docs/technical/tech-stack.md`.
   - Flujo del agente: detiene cualquier modificación directa en `src/`, analiza impacto con `graphify` (si está activo), sincroniza versiones si corresponde (`fspec update --refresh-stack`) y presenta un plan formal (`/ui-plan` o `/plan`) solicitando tu aprobación explícita.
3. **Ruta 3 — Sin parche disponible o exclusivo de tooling de desarrollo:**
   - Informa el detalle exacto (GHSA, cadena de dependencia, exposición real) y pregunta al usuario si desea aplicar un *workaround* o descartar la alerta en GitHub con motivo documentado (`tolerable_risk` o `inaccurate`).

---

## 4. Defensa en Profundidad (3 Capas de Guardrails)

Para evitar cambios sin trazabilidad en código fuente, `frontend-spec` aplica tres capas complementarias:

1. **Capa 1 — Hook `PreToolUse` multi-harness (`.agents/hooks/spec_backlog_guard.py` / `.spec/hooks/spec_backlog_guard.py`):** Bloquea en tiempo de edición de agentes cualquier modificación a código fuente frontend si no existe un `REQ-UI-*` activo en `docs/backlog/pending.md`, si el archivo no figura en `Fronteras y Artefactos` o si la `Versión Objetivo` no es SemVer válida (ej. `v0.2.0`).
2. **Capa 2 — Hook `pre-commit` (`fspec check --staged`):** Valida el staging de Git antes de confirmar un commit local.
3. **Capa 3 — CI (`--ci github`):** Ejecuta `fspec check` en Pull Requests y pushes mediante `.github/workflows/frontend-spec-check.yml`.

Configuración de la Capa 1 (`PreToolUse` y `Stop`) en `.spec/config.yaml`:

```yaml
hooks:
  pre_tool_use_mode: deny # deny | ask | off
  stop_check_enabled: true # true | false
```

- `pre_tool_use_mode`:
  - `deny` *(por defecto)*: bloquea la edición con mensaje accionable.
  - `ask`: solicita confirmación humana antes de editar.
  - `off`: desactiva la evaluación sin borrar el hook. En Antigravity también puede deshabilitarse por harness con `"enabled": false` dentro de `"frontend-spec-backlog-guard"` en `.agents/hooks.json` (preservado por `fspec update`).
- `stop_check_enabled` *(por defecto `true`)*: habilita el hook **`Stop`** (`spec_stop_check.py`) en los 4 harnesses con soporte de hooks (**Antigravity, Claude Code, Cursor y Grok Build**). Al cerrar el turno, ejecuta `fspec check --dir <project_root>` (sin `--strict-backlog`, para evitar falsos positivos durante `/plan`) y aplica **guardias anti-bucle estrictas** (máximo 1 auto-continuación por turno; sale inmediatamente con `{}` ante `continuationActive: true`, `terminationReason` distinto de `NO_TOOL_CALL`, `stop_hook_active: true`, `loop_count >= 1` o `status` `aborted`/`error`). Además es 100% *fail-open* ante JSON inválido, CLI ausente o timeout.

Adaptadores `PreToolUse` y `Stop` por harness (scripts compartidos `.spec/hooks/spec_backlog_guard.py` y `.spec/hooks/spec_stop_check.py`, copias idénticas en `.agents/hooks/` para Antigravity):

| Harness | Archivo de Configuración | Formato CLI | `PreToolUse` | `Stop` (si `fspec check` falla) |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `.agents/hooks.json` (merge por clave `frontend-spec-backlog-guard`) | `--format antigravity` *(por defecto)* | Exit `0`, JSON `{"decision": "allow"\|"deny"\|"ask", "reason": "..."}` | Exit `0`, JSON `{"decision": "continue", "reason": "..."}` |
| **Claude Code** | `.claude/settings.json` (merge en `hooks.PreToolUse` y `hooks.Stop` preservando `permissions`, `env` y MCPs) | `--format claude` | Exit `0`, `{}` en `allow`; `hookSpecificOutput` en `deny`/`ask` | Exit `0`, JSON `{"decision": "block", "reason": "..."}` |
| **Cursor** | `.cursor/hooks.json` (merge en `hooks.preToolUse` y `hooks.stop` preservando `"version": 1` y hooks ajenos) | `--format cursor` | Exit `0`, `{"permission": "allow"\|"deny"\|"ask", "user_message", "agent_message"}` | Exit `0`, JSON `{"followup_message": "..."}` |
| **Grok Build** | `.grok/hooks/frontend-spec-backlog-guard.json` (archivo dedicado) | `--format grok` | Exit `0` en `allow`/`ask`; **`stderr` + exit `2` en `deny`** (`/hooks-trust`) | **`stderr` + exit `2`** (máx. 1 reintento por anti-bucle) |

---

## 5. Equivalencia de Comandos por Harness

`frontend-spec` adapta los disparadores conversacionales a la interfaz nativa de cada herramienta:

| Harness | Archivo de Regla Instalado | Comandos / Workflows UI | Estrategia de Entrevista Interactiva |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `.agents/rules/frontend-spec.md` | Slash nativos: `/grill-me`, `/plan`, `/boost`, `/goal`, `/diagnose`, `/code-review`, `/compact` | `/grill-me` interactivo nativo |
| **Claude Code** | `CLAUDE.md` (bloque gestionado) | `/ui-bootstrap`, `/ui-grill`, `/ui-plan`, `/ui-resolve` (`.claude/commands/`) | Herramienta `AskUserQuestion` (2-4 decisiones, `(Recommended)` primero) |
| **Cursor** | `.cursor/rules/frontend-spec.mdc` | `/ui-bootstrap`, `/ui-grill`, `/ui-plan` (`.cursor/commands/`) | Herramienta `AskQuestion` por tarjeta interactiva |
| **Windsurf** | `.windsurfrules` (bloque gestionado) | `/ui-bootstrap`, `/ui-grill`, `/ui-plan`, `/ui-execute` (`.windsurf/workflows/`) | Pausa estructurada en chat (`A) (Recomendado) / B) / C)`) |
| **Grok Build** | `.grok/hooks/frontend-spec-backlog-guard.json` *(guardrail `PreToolUse`)* | Hook `PreToolUse` (`Edit\|Write`); activar con `/hooks-trust` | N/A (adaptador dedicado al guardrail `PreToolUse`) |

---

## Siguiente Paso

- Consulta todos los flags del CLI, estructura de archivos y contratos congelados en [Guía 04: Referencia de CLI, Harnesses, Estructura y Contratos](04-cli-harnesses-and-contracts.md).
- Vuelve al índice principal en [README.md](../README.md).
