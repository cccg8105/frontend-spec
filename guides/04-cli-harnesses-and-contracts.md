# Guía 04: Referencia de CLI, Harnesses, Estructura y Contratos

Esta guía concentra la referencia técnica completa de instalación, subcomandos CLI, arquitectura del framework y del proyecto consumidor, coexistencia en monorepos y garantías de estabilidad SemVer desde `v1.0.0`.

---

## 1. Instalación y Actualización

### Prerrequisitos del Sistema y GitHub CLI (`gh`)

1. **Python `>=3.9`:** `frontend-spec` utiliza exclusivamente la biblioteca estándar de Python sin dependencias externas en tiempo de ejecución.
2. **Git:** Necesario para inicialización del historial y la activación del hook `.git/hooks/pre-commit`.
3. **GitHub CLI (`gh`) — Prerrequisito para Diagnóstico de Vulnerabilidades (Dependabot):** Para que los agentes de IA y `fspec check --security` puedan consultar alertas de seguridad de GitHub y PRs de Dependabot automáticamente, instala `gh` y autentica tu sesión:

```bash
# Windows (winget)
winget install --id GitHub.cli

# macOS (Homebrew)
brew install gh

# Debian / Ubuntu Linux
sudo apt update && sudo apt install gh

# Autenticación y verificación de permisos sobre alertas de seguridad
gh auth login
gh auth status
# Si tu token actual no tiene permiso para alertas de Dependabot en repos privados/propios:
gh auth refresh -s security_events
# Prueba rápida dentro del repositorio del proyecto:
gh api "repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=1"
```

### Instalación del CLI (`frontend-spec` / `fspec`)

```bash
# Instalación global recomendada desde GitHub (uv)
uv tool install git+https://github.com/cccg8105/frontend-spec.git

# Instalación reproducible fijada a un tag de release (recomendada para equipos/CI)
uv tool install git+https://github.com/cccg8105/frontend-spec.git@v1.3.0

# Instalación directa desde el wheel publicado en GitHub Releases (sin clonar el repo)
uv tool install https://github.com/cccg8105/frontend-spec/releases/download/v1.3.0/frontend_spec-1.3.0-py3-none-any.whl

# Alternativa con pipx o ejecución efímera sin instalación global
pipx install git+https://github.com/cccg8105/frontend-spec.git
uvx --from git+https://github.com/cccg8105/frontend-spec.git frontend-spec --version

# Instalación local desde el repositorio clonado (desarrollo / contribución)
uv tool install --from . frontend-spec
pip install -e .

# Actualización del CLI global y sincronización segura en un proyecto consumidor
uv tool upgrade frontend-spec
fspec update --dir . --dry-run
fspec update --dir .
```

También dispone de los lanzadores locales [`fspec`](../fspec) y [`fspec.ps1`](../fspec.ps1) dentro del repositorio del framework.

---

## 2. Catálogo de Subcomandos (`frontend-spec` / `fspec`)

| Comando | Flags Principales | Propósito |
| :--- | :--- | :--- |
| `fspec init [ruta]` | `--dir`, `--harness {all,antigravity,cursor,claude,windsurf,grok}`, `--versioning {semver,calver,sequential}`, `--ecosystem {nextjs,remix,nuxt,sveltekit,solid,qwik,astro,angular,vue-vite,react-vite}`, `--mode {auto,greenfield,brownfield}`, `--ci {none,github}`, `-i/--interactive`, `-f/--force` | Inicializa `.spec/`, `docs/`, blueprints, reglas del harness, hooks `PreToolUse` multi-harness, skills (incluyendo `frontend-deploy`), `.graphifyignore`, `.gitignore`, hook `pre-commit` y opcionalmente el guardrail `.github/workflows/frontend-spec-check.yml` (`--ci github`). |
| `fspec update [ruta]` | `--dir`, `--harness`, `--dry-run`, `--refresh-stack`, `--ci {none,github}` | Actualiza de forma idempotente `.spec/templates/`, skills, comandos `/ui-*`, bloques delimitados de reglas, hook `pre-commit` y workflow CI gestionado (`# FRONTEND-SPEC-CI-MANAGED`) **sin destruir `docs/` existentes**. Con `--refresh-stack`, re-detecta `package.json` y sincroniza `.spec/config.yaml` y `tech-stack.md`. |
| `fspec bootstrap [ruta]` | `--dir`, `--mode {auto,full,progressive}`, `--reset` | Escanea un proyecto existente (Brownfield), detecta Storybook e inventaria `*.stories.*`, actualiza `tech-stack.md` / `.spec/config.yaml` y genera `.spec/bootstrap-report.md` preservando casillas `- [x]`. |
| `fspec req:new [titulo]` | `--dir`, `--domain`, `--priority {P1,P2,P3}`, `--impact {MAJOR,MINOR,PATCH}`, `--version`, `--uf`, `--tokens`, `--fast-track`, `--with-change-spec`, `--per-file` (`--multi-file`), `--from-audit` | Crea bloques `REQ-UI-*` inline en `docs/backlog/pending.md` (`single-file`) o independientes en `docs/backlog/items/<REQ-ID>.md` (`--per-file` o `backlog.mode: multi-file` en `.spec/config.yaml`), promueve hallazgos `AUDIT-UI-*` y ejecuta `fspec sync`. |
| `fspec sync [ruta]` | `--dir`, `--export-tokens` | Reconstruye de forma idempotente las tablas en `docs/backlog/index.md`, el bloque consolidado `<!-- SYNC:ITEMS:START/END -->` en `docs/backlog/pending.md` (agrupado por `## Milestone vX.Y.Z` SemVer ascendente con impacto máximo `MAJOR > MINOR > PATCH` para determinar el siguiente bump SemVer), `docs/functional/index.md` y `docs/design/index.md`; con `--export-tokens` genera `.spec/specs/design.tokens.json` en formato W3C DTCG. |
| `fspec check [ruta]` | `--dir`, `--staged`, `--strict-tokens`, `--security`, `--strict-backlog`, `--guard-path`, `--hook-mode {deny,ask,off}` | Valida enlaces relativos, `artifact_type`, sintaxis Mermaid, tokens, sidecars `*.tokens.json` (W3C DTCG), Rolling Window (`<= 3` filas en `## Historial de Revisiones`), esquemas `.spec/specs/*.json` contra Draft-07, requerimientos en `pending.md` y `items/*.md`, desincronización de `<!-- SYNC:ITEMS:START/END -->` (`[WARN]` por defecto, `[ERROR]` con `--strict-backlog`), consistencia de `Referencia Funcional` no vacía en no-`PATCH`, commits staged (`--staged`), hexadecimales quemados (`--strict-tokens`), cobertura `UF-*` (`--strict-backlog`), alertas abiertas de Dependabot en GitHub vía `gh` CLI (`--security`, bloqueante ante `critical`/`high`), y evaluación `PreToolUse` por ruta (`--guard-path` / `--hook-mode`) emitiendo JSON estricto camelCase (`decision`, `reason`). |
| `fspec resolve <REQ-ID>` | `--dir`, `--bump`, `--force-version` | Retira un requerimiento desde `pending.md` o `docs/backlog/items/<REQ-ID>.md`, lo archiva en `docs/backlog/changelog.md` manteniendo Rolling Window, resincroniza `<!-- SYNC:ITEMS:START/END -->` y `index.md`, y actualiza opcionalmente la versión en el manifiesto (`package.json` y `.spec/config.yaml`) bloqueando downgrades salvo `--force-version`. |

---

## 3. Estructura del Repositorio y Proyecto Consumidor

### Estructura del Framework (`frontend-spec`)

```text
frontend-spec/
├── .gitignore                                # Exclusiones Node, meta-frameworks, Playwright y Python CLI
├── CHANGELOG.md                              # Historial SemVer 2.0.0 del framework
├── README.md                                 # Portada ejecutiva y mapa de accesos (Hub & Spoke)
├── pyproject.toml                            # Empaquetado Hatchling (Python >=3.9, cero dependencias)
├── fspec / fspec.ps1                         # Lanzadores CLI locales POSIX y PowerShell
│
├── guides/                                   # Guías operativas modulares por escenario de uso
│   ├── 01-new-projects-greenfield.md
│   ├── 02-existing-projects-brownfield.md
│   ├── 03-daily-workflow-two-speeds.md
│   └── 04-cli-harnesses-and-contracts.md
│
├── cli/                                      # Motor CLI determinista en biblioteca estándar Python
│   ├── main.py                               # Punto de entrada CLI UTF-8
│   ├── tests/                                # Matriz modular de 6 suites (25 pruebas unitarias, integración y E2E)
│   └── frontend_spec/
│       ├── commands/                         # 7 subcomandos: init, update, bootstrap, req:new, sync, check, resolve
│       ├── detector/                         # Detectores multi-ecosistema (10 perfiles + Storybook) y version_extractor
│       └── validator/                        # Validador Draft-07, W3C DTCG, tokens quemados, enlaces, Mermaid y --staged
│
├── schemas/                                  # 8 contratos JSON Schema Draft-07 (cero dependencias)
├── harnesses/                                # Reglas y hooks por IDE/CLI (antigravity, claude, cursor, windsurf, grok)
├── templates/                                # Activos distribuibles parametrizados (.spec/, hooks, slash commands)
├── examples/
│   └── sample-dashboard-ui/                  # Proyecto piloto de referencia (React + Vite + TS + Tailwind + MSW)
└── agent-prompts/                            # Protocolo Gatekeeper agnóstico y comandos paso a paso
```

### Estructura Generada en un Proyecto Consumidor

Al ejecutar `fspec init` (y `fspec bootstrap` en Brownfield) en una aplicación destino, el repositorio recibe:

```text
mi-app-frontend/
├── .spec/
│   ├── config.yaml                           # Perfil de ecosistema, versionamiento, rutas y harnesses activos
│   ├── bootstrap-report.md                   # Mapa GPS de inventario Brownfield (generado por fspec bootstrap)
│   ├── specs/                                # Sidecars JSON opcionales validados contra schemas/ Draft-07
│   └── templates/                            # 12 blueprints de consulta (user flow, ui contracts, tokens, tests)
├── docs/
│   ├── functional/                           # index.md + user-flows/UF-*.md (con diagramas Mermaid y estados borde)
│   ├── design/                               # index.md + tokens-and-themes.md (claro/oscuro, contraste, CSS vars)
│   ├── technical/                            # index.md, tech-stack.md, component-hierarchy.md, routing, state, deploy
│   └── backlog/                              # index.md, pending.md, audit-proposals.md, changelog.md, versioning-strategy.md
├── .gitignore / .graphifyignore              # Exclusiones frontend para Git y Graphify
├── .git/hooks/pre-commit                     # Guardrail Git portable (fspec check --staged)
├── .github/workflows/
│   └── frontend-spec-check.yml               # Guardrail CI opt-in (--ci github, gestionado con marcador)
└── [Adaptadores del harness]                 # .agents/ (hooks.json + spec_backlog_guard.py), .spec/hooks/spec_backlog_guard.py, CLAUDE.md + .claude/settings.json, .cursor/hooks.json, .windsurfrules + .windsurf/, .grok/hooks/frontend-spec-backlog-guard.json
```

---

## 4. Coexistencia en Monorepos y Defensa en Profundidad (3 Capas)

* **Bloques Delimitados y Fusión JSON Segura:** Todos los archivos Markdown compartibles utilizan marcadores `<!-- FRONTEND-SPEC:START -->`..`<!-- FRONTEND-SPEC:END -->` (`CLAUDE.md`, `.windsurfrules`) y `# FRONTEND-SPEC:START`..`# FRONTEND-SPEC:END` (`.git/hooks/pre-commit`). Para hooks `PreToolUse` y `Stop`, `fspec init` y `fspec update` fusionan únicamente las entradas gestionadas (`spec_backlog_guard.py` y `spec_stop_check.py`) en `.agents/hooks.json` (preservando `"enabled": false` y hooks ajenos), `.claude/settings.json` (preservando `permissions`, `env`, MCPs y entradas ajenas en `hooks.PreToolUse`/`hooks.Stop`) y `.cursor/hooks.json` (preservando `"version": 1` y entradas ajenas en `hooks.preToolUse`/`hooks.stop`). Si el JSON existente es inválido, emiten `[WARN]` y omiten la escritura. En Grok Build se instala el archivo dedicado `.grok/hooks/frontend-spec-backlog-guard.json`.
* **Defensa en Profundidad de 3 Capas (`PreToolUse` + `Stop` -> `pre-commit` -> CI):**
  1. **Capa 1 (`PreToolUse` y `Stop`):**
     - **`PreToolUse`:** El script compartido `.spec/hooks/spec_backlog_guard.py` (y copia idéntica en `.agents/hooks/spec_backlog_guard.py`, 100% `stdlib`, fail-open) traduce la decisión de `fspec check --guard-path <archivo>` con `--format {antigravity,claude,cursor,grok}`. Exige `REQ-UI-*` activo en `docs/backlog/pending.md`, coincidencia en `Fronteras y Artefactos` y `Versión Objetivo` SemVer válida (`^v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$`). Configurable con `hooks.pre_tool_use_mode: deny|ask|off` en `.spec/config.yaml` o `--hook-mode`.
     - **`Stop`:** El script compartido `.spec/hooks/spec_stop_check.py` (copia idéntica LF en `.agents/hooks/spec_stop_check.py`, 100% `stdlib`, fail-open) está habilitado por defecto mediante `hooks.stop_check_enabled: true` en `.spec/config.yaml`. Al cerrar el turno ejecuta `fspec check --dir <project_root>` (sin `--strict-backlog` para evitar falsos positivos durante `/plan`) y aplica **guardia anti-bucle** (máximo 1 auto-continuación por turno: ignora y devuelve `{}` ante `continuationActive: true`, `terminationReason` distinto de `NO_TOOL_CALL`, `stop_hook_active: true`, `loop_count >= 1` o `status` `aborted`/`error`).

| Harness | Archivo de Configuración | Flag `--format` | `PreToolUse` | `Stop` (si `fspec check` falla) |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `.agents/hooks.json` | `antigravity` *(default)* | Exit `0`, JSON `{"decision": "allow"\|"deny"\|"ask", "reason": "..."}` | Exit `0`, JSON `{"decision": "continue", "reason": "..."}` |
| **Claude Code** | `.claude/settings.json` | `claude` | Exit `0`, `{}` en `allow`; `hookSpecificOutput` en `deny`/`ask` | Exit `0`, JSON `{"decision": "block", "reason": "..."}` |
| **Cursor** | `.cursor/hooks.json` | `cursor` | Exit `0`, `{"permission": "allow"\|"deny"\|"ask", "user_message", "agent_message"}` | Exit `0`, JSON `{"followup_message": "..."}` |
| **Grok Build** | `.grok/hooks/frontend-spec-backlog-guard.json` | `grok` | Exit `0` en `allow`/`ask`; `stderr` + exit `2` en `deny` (`/hooks-trust`) | `stderr` + exit `2` |
  2. **Capa 2 (`pre-commit` / `fspec check --staged`):** Al hacer `git commit`, bloquea cambios en código fuente frontend (`src/`, `app/`, `pages/`, `components/`, etc.) sin un `REQ-UI-*` activo cuyas fronteras cubran esos archivos (escape de emergencia: `git commit --no-verify`).
  3. **Capa 3 (CI / `--ci github`):** Valida el repositorio completo en Pull Requests mediante `.github/workflows/frontend-spec-check.yml`.

---

## 5. Contratos Públicos y JSON Schemas (`v1.0.0+`)

A partir de `v1.0.0`, `frontend-spec` congela sus contratos públicos bajo **Semantic Versioning 2.0.0** estricto:

1. **Contratos CLI:** Nombres de los 7 subcomandos, alias `fspec`, flags principales y códigos de salida (`0` éxito, `1` fallo de validación o contrato).
2. **Contratos de Schemas (`schemas/`):** Los 8 esquemas JSON Schema Draft-07 (subconjunto cero dependencias):
   - [`schemas/requirement.schema.json`](../schemas/requirement.schema.json)
   - [`schemas/user-flow.schema.json`](../schemas/user-flow.schema.json)
   - [`schemas/design/tokens-and-themes.schema.json`](../schemas/design/tokens-and-themes.schema.json)
   - [`schemas/technical/component-hierarchy.schema.json`](../schemas/technical/component-hierarchy.schema.json)
   - [`schemas/technical/routing-and-rendering.schema.json`](../schemas/technical/routing-and-rendering.schema.json)
   - [`schemas/technical/data-fetching-and-state.schema.json`](../schemas/technical/data-fetching-and-state.schema.json)
   - [`schemas/technical/tech-stack.schema.json`](../schemas/technical/tech-stack.schema.json)
   - [`schemas/technical/deployment-strategy.schema.json`](../schemas/technical/deployment-strategy.schema.json)
3. **Contratos de Plantillas y Prompts:** Separación `.spec/` vs. `docs/` en `templates/`, adaptadores en `harnesses/` y protocolo Gatekeeper en `agent-prompts/`.

Cualquier cambio incompatible en estos contratos requerirá un incremento `MAJOR` (`2.0.0`).

---

- Vuelve al índice principal en [README.md](../README.md).
