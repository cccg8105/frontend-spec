# Registro de Cambios (Changelog)

Todos los cambios notables en `frontend-spec` se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y este proyecto se adhiere a [Semantic Versioning 2.0.0](https://semver.org/lang/es/).

---

## Guía de Versionamiento Semántico (SemVer)

Las versiones del framework se estructuran bajo `MAJOR.MINOR.PATCH` (mientras el prefijo sea `0.y.z`, el framework se encuentra en desarrollo inicial previo a estabilizar su API pública en `1.0.0`):

- **MAJOR (x.0.0):** Cambios que rompen la compatibilidad hacia atrás (*breaking changes*). Ejemplos: reestructuración obligatoria de `.spec/` o `docs/`, cambios incompatibles en campos requeridos de `schemas/` que invaliden especificaciones anteriores, o eliminación/cambio incompatible de comandos o flags en el CLI.
- **MINOR (0.x.0):** Nuevas capacidades compatibles hacia atrás. Ejemplos: nuevos blueprints en `.spec/templates/`, soporte para nuevos harnesses de IA, nuevos detectores de ecosistemas frontend (React, Next.js, Vue/Nuxt, SvelteKit, Astro, Angular), nuevos subcomandos o validaciones opcionales.
- **PATCH (0.0.x):** Correcciones y ajustes compatibles hacia atrás. Ejemplos: corrección de expresiones regulares en validadores, ajustes de plantillas/enlaces o mejoras de documentación sin alterar contratos.

---

## [Unreleased]

### Added
- Sugerencia determinista `[RELEASE-HINT]` en `fspec resolve` (`cli/frontend_spec/commands/resolve_cmd.py`) al cerrar el último requerimiento activo de un milestone SemVer `vX.Y.Z` o al pasar `--bump`, proponiendo los comandos `git tag`, `git push --follow-tags` y `gh release create`, e `[INFO]` con los requerimientos restantes en caso contrario.
- Instrucciones de propuesta explícita de tag `vX.Y.Z` y GitHub Release tras integrar a `main` (sin crear ni pushear tags silenciosamente) en `agent-prompts/AGENTS.md`, `agent-prompts/commands/04_execute_requirement.md` y `guides/03-daily-workflow-two-speeds.md`.
- Suite de pruebas `cli/tests/test_release_hint.py` cubriendo ítem intermedio, último ítem del milestone y flag `--bump`.
- Regla operativa del repositorio en `.agents/rules/repo-workflow.md` con ciclo Git por bloque de cambios, actualización obligatoria de `CHANGELOG.md`, prohibición de emojis y versionamiento SemVer vía `python scripts/bump_version.py <X.Y.Z>` y `--check`.
- Soporte de backlog `--per-file` (alias `--multi-file` y configuración `backlog.mode: multi-file` en `.spec/config.yaml`) en `fspec req:new`, escribiendo requerimientos en `docs/backlog/items/<REQ-ID>.md` y resincronizando automáticamente.
- Función `collect_active_requirements(backlog_dir)` y renderizador consolidado `<!-- SYNC:ITEMS:START/END -->` en `sync_index_cmd.py` y `templates/.spec/docs/backlog/pending.md`, agrupando ítems inline y de `items/*.md` por `## Milestone vX.Y.Z` (SemVer ascendente) con impacto máximo agregado (`MAJOR > MINOR > PATCH`) para determinar el siguiente bump SemVer.
- Soporte completo en `resolve_cmd.py` y `check_cmd.py` para resolver y validar ítems en `docs/backlog/items/*.md`, auto-sincronizar al resolver y detectar desincronización de `<!-- SYNC:ITEMS:START/END -->` (`[WARN]` por defecto y `[ERROR]` con `--strict-backlog`).
- Backlog interno del framework en `docs/backlog/pending.md`, `docs/backlog/index.md` y `docs/backlog/changelog.md`.
- Suite de pruebas `cli/tests/test_per_file_and_pending_sync.py` cubriendo `--per-file`, `--multi-file`, `backlog.mode: multi-file`, `<!-- SYNC:ITEMS:START/END -->`, `resolve` desde `items/` y detección de *sync drift* en `check`.
- Hook `Stop` multi-harness (`templates/.spec/hooks/spec_stop_check.py` y copia idéntica LF en `templates/.agents/hooks/spec_stop_check.py`, 100% `stdlib`, *fail-open*) habilitado por defecto en **Antigravity, Claude Code, Cursor y Grok Build** mediante `hooks.stop_check_enabled: true` en `.spec/config.yaml`: ejecuta `fspec check --dir <project_root>` (sin `--strict-backlog`), incluye guardias anti-bucle estrictas (máx. 1 auto-continuación por turno), parser `--format` seguro que no aborta con exit `2`, traducción por harness (`continue` / `block` / `followup_message` / `stderr` + exit `2` en Grok), plantillas de hooks actualizadas y fusión JSON segura en `update_cmd.py` para `PreToolUse`/`preToolUse` y `Stop`/`stop`.
- Alineación del **flujo autónomo exacto de 12 pasos** y **Autonomía Operativa del Agente** (sin exigir comandos CLI manuales al usuario) en `agent-prompts/AGENTS.md`, `agent-prompts/commands/04_execute_requirement.md`, `templates/.spec/skills/frontend-spec/SKILL.md`, las 4 reglas `harnesses/*`, `templates/.claude/commands/ui-resolve.md` y `templates/.windsurf/workflows/ui-execute.md`, incluyendo `fspec sync && fspec check` en Carril Completo, `fspec sync` en Fast-Track (`PATCH`), bucle de pruebas en Paso 8, `/code-review` + Checklist `Pre-Resolve` + `[x]` en Paso 9, `graphify update` condicional en Paso 10, `fspec resolve <REQ-UI-ID> [--bump]` (reemplazando archivado manual a `changelog.md`) y validación automática por hook `Stop` en Paso 12.
- Diagrama Mermaid `flowchart TD` del flujo autónomo de 12 pasos en `guides/03-daily-workflow-two-speeds.md` y documentación de `Stop` hook / `hooks.stop_check_enabled` / anti-bucle en `guides/03-daily-workflow-two-speeds.md`, `guides/04-cli-harnesses-and-contracts.md` y `README.md`.
- Suite de pruebas `cli/tests/test_stop_hook_and_prompt_alignment.py` cubriendo igualdad byte/LF de `spec_stop_check.py`, ejecución E2E para los 4 formatos, guardias anti-bucle, `stop_check_enabled: false`, fail-open, merge JSON seguro (`--dry-run` y preservación de hooks ajenos) y verificaciones anti-*doc drift* en los 9 archivos de prompts/skills/harnesses/comandos.
- Soporte multi-harness `PreToolUse` ampliado a **Claude Code, Cursor y Grok Build** (5to harness oficial `"grok"` en `HARNESS_NAMES` y `--harness`): script compartido `templates/.spec/hooks/spec_backlog_guard.py` (sincronizado de forma idéntica en `templates/.agents/hooks/spec_backlog_guard.py`) con flag `--format {antigravity,claude,cursor,grok}`, extracción desde `toolCall.args` y `tool_input`, resolución de raíz vía `CLAUDE_PROJECT_DIR`, traducción exacta de contratos por harness (incluyendo `stderr` + exit code `2` para `deny` en Grok Build), plantillas `harnesses/claude/settings.hooks.json`, `harnesses/cursor/hooks.json` y `harnesses/grok/hooks.json`, fusión JSON segura en `.claude/settings.json` y `.cursor/hooks.json` preservando configuraciones ajenas, instalación dedicada en `.grok/hooks/frontend-spec-backlog-guard.json`, exclusión de `.grok/` en `bootstrap`, `check` y `ecosystem_detector`, documentación actualizada (incluyendo `/hooks-trust`) y pruebas E2E parametrizadas.
- Guardrail `PreToolUse` (Capa 1 de defensa en profundidad: `PreToolUse` -> `pre-commit` -> CI) para agentes de IA en Antigravity: `evaluate_guard_path()` y flags `--guard-path` / `--hook-mode {deny,ask,off}` en `fspec check` emitiendo JSON estricto camelCase (`decision`, `reason`), script agnóstico y fail-open `templates/.agents/hooks/spec_backlog_guard.py`, configuración `harnesses/antigravity/hooks.json`, fusión JSON segura preservando hooks ajenos y `"enabled": false` en `init`/`update`, clave opcional `hooks.pre_tool_use_mode: deny` en `templates/.spec/config.yaml`, y validación de `REQ-UI-*` activo, coincidencia en `Fronteras y Artefactos` y `Versión Objetivo` SemVer válida.
- Modelo de **3 Capas** (`Living Specs` en `docs/functional/`, `docs/design/`, `docs/technical/` + `Backlog` en `docs/backlog/pending.md` + `Detalle de Cambio` inmutable en `docs/backlog/changes/<REQ-ID>.md`): nueva propiedad `references.change_spec` en `schemas/requirement.schema.json`, plantilla `_template_change_spec.md`, flag `--with-change-spec` en `fspec req:new`, validación estricta en `fspec check` para `MAJOR`/`MINOR` activos y enlaces existentes, recordatorio dual funcional/técnico en `fspec resolve`, regla **"Enriquecer antes de crear"** sobre `UF-*` en Full y Fast-Track (`PATCH`), y diagramas Mermaid (`flowchart LR` / `flowchart TD`) en `README.md`, `guides/03-daily-workflow-two-speeds.md`, prompts y skills (`34/34` pruebas en verde).
- Compuerta `Pre-Resolve` de sincronización técnica y de diseño (`docs/technical/*`, `docs/design/*`) por iteración en prompts (`AGENTS.md`, `04_execute_requirement.md`), skill `frontend-spec/SKILL.md`, guía `guides/03-daily-workflow-two-speeds.md` y recordatorio determinista en `resolve_cmd.py`.
- Estrategia unificada de ramas y promoción (`PR -> CI (+ Preview)`, `main -> Staging`, `tag vX.Y.Z -> Producción`) en `templates/.spec/docs/technical/deployment-strategy.md`, `templates/.spec/templates/_template_deployment.md` y guías operativas, alineada con `fspec resolve` (integración) vs. `fspec resolve --bump` + tag (release) y con adaptación explícita para PaaS y monorepos.
- Contrato de variables públicas por ambiente en `schemas/technical/deployment-strategy.schema.json` (propiedades opcionales aditivas `branching_model`, `environments`, `required`, `ci_source`, `environments` en items), tablas de variables (`vars.*`), `.env.example` sin secretos y auditoría `gh variable/secret list`.
- Nueva skill bajo demanda `frontend-deploy` en `templates/.spec/skills/frontend-deploy/SKILL.md`, instalada en los 4 harnesses (`antigravity`, `claude`, `cursor`, `windsurf`) y referenciada en `agent-prompts/` y `harnesses/`.
- Flag opt-in `--ci {none,github}` en `fspec init` y `fspec update` para instalar/actualizar el guardrail de servidor `.github/workflows/frontend-spec-check.yml` (`# FRONTEND-SPEC-CI-MANAGED`) fijado al tag del framework (con fallback automático a `@main`), respetando workflows personalizados y otros workflows existentes.
- Trazabilidad inversa `UF-* -> REQ-UI-*` (`[WARN]` por defecto y `--strict-backlog` en `fspec check`), agrupación automática bajo `## Milestone vX.Y.Z` en `new_req_cmd.py`, filtrado de bloques cercados y columna `Version` ordenada por SemVer/prioridad en `sync_index_cmd.py`, y refuerzo del flujo Greenfield multi-iteración en `AGENTS.md`, `03_create_requirement.md`, skills y `guides/01-new-projects-greenfield.md` (`31/31` pruebas en verde).

### Changed
- Migrado el adaptador de workspace y las skills de Antigravity desde `.gemini/` hacia `.agents/` (`.agents/rules/frontend-spec.md` y `.agents/skills/`), incorporando deteccion dual y migracion segura de rutas legacy `.gemini/` en `fspec update` (preservando contenido del usuario fuera de `FRONTEND-SPEC:START/END`, sin eliminar archivos ajenos y podando directorios vacios; cero escrituras en `--dry-run`) y manteniendo `.gemini` junto con `.agents` en las listas de exclusion de `bootstrap`, `check` y `ecosystem_detector`.
- Actualizados `agent-prompts/commands/02d_plan_ui_guarantees_and_deploy.md`, `guides/01-new-projects-greenfield.md`, `guides/03-daily-workflow-two-speeds.md` y `guides/04-cli-harnesses-and-contracts.md` con el flujo `frontend-deploy` y `--ci github`.

### Fixed
- Matriz de versiones de Python en `.github/workflows/ci.yml` actualizada de `["3.9", "3.12"]` a `["3.11", "3.13"]` para alinear el CI con versiones activas disponibles en runners `ubuntu-latest` (Ubuntu 26.04) y `windows-latest`.

### Planned
- Compuerta obligatoria `Pre-Resolve` de revisión y actualización de documentación técnica y de diseño (`tokens-and-themes.md`, `component-hierarchy.md`, `routing-and-rendering.md`, `data-fetching-and-state.md`, `tech-stack.md`, `deployment-strategy.md`) por iteración en `04_execute_requirement.md`, `AGENTS.md`, `frontend-spec/SKILL.md`, `guides/03-daily-workflow-two-speeds.md` y recordatorio de `Referencia Técnica` en `resolve_cmd.py`.

---

## [1.3.0] - 2026-11-14

### Added
- Protocolo estandarizado de **Diagnóstico y Remediación de Vulnerabilidades (Dependabot + GitHub CLI `gh`)**:
  - Prerrequisito explícito de instalación y autenticación de **GitHub CLI (`gh`)** (`gh auth login`, scope `security_events`) en `README.md`, `guides/01-new-projects-greenfield.md` y `guides/04-cli-harnesses-and-contracts.md`.
  - Flujo de 3 rutas documentado en `guides/03-daily-workflow-two-speeds.md`, `agent-prompts/AGENTS.md`, reglas multi-harness (`harnesses/`), skills (`frontend-spec`, `webapp-testing`), comandos/workflows (`/ui-plan`, `/ui-resolve`, `/ui-execute`) y `tech-stack.md`: **Ruta 1 (`PATCH` Fast-Track bajo `REQ-UI-SEC-*`)** para parches compatibles y `overrides`, **Ruta 2 (`MINOR`/`MAJOR` Carril Completo)** con aprobación explícita ante *breaking changes* en `src/`, y **Ruta 3** para alertas sin parche o dev-tooling no expuesto.
  - Nuevo flag opt-in `--security` en `fspec check` (`audit_github_dependabot_alerts()` en `check_cmd.py`), que valida `gh` en PATH, consulta `repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=100`, reporta versión parcheada (`first_patched_version`) y bloquea con código `1` ante vulnerabilidades `critical` o `high` abiertas.
- Prueba unitaria `test_check_security_dependabot_gh_cli` en `cli/tests/test_validator_and_negative.py` (ampliando la suite a `25` casos en `6` módulos).

---

## [1.2.0] - 2026-11-14

### Added
- Soporte de exportacion y validacion **W3C Design Tokens Community Group (DTCG)**:
  - Flag `--export-tokens` en `fspec sync` para exportar `docs/design/tokens-and-themes.md` hacia `.spec/specs/design.tokens.json` con modos `light`/`dark` en `$extensions.mode` y tipografía.
  - Reconocimiento y validación estructural automática de sidecars `*.tokens.json` en `fspec check` mediante `validate_w3c_tokens_dict()`.
  - Flag opt-in `--strict-tokens` en `fspec check` (`scan_burned_hex_tokens()`) para detectar colores hexadecimales quemados en archivos de componentes UI fuera de definiciones de tema/tokens.
- Tres nuevos perfiles de ecosistema en `ECOSYSTEM_PROFILES`, detector CLI, `_resolve_component_artifact()`, `tech-stack.schema.json` y `_template_ui_component.md`: **Remix (`remix`)**, **SolidJS (`solid`)** y **Qwik (`qwik`)**, ampliando la cobertura oficial de 7 a 10 ecosistemas.
- Integración opcional con **Storybook**: detección automática (`has_storybook`) por paquetes `@storybook/*` o directorio `.storybook/`, inventario de historias `*.stories.*` en `fspec bootstrap` (`.spec/bootstrap-report.md` y fila condicional en `docs/technical/tech-stack.md`), y sección CSF 3.0 + `@storybook/addon-a11y` + `play()` dentro de `_template_ui_component.md`.

### Changed
- Actualización de `README.md`, `guides/04-cli-harnesses-and-contracts.md`, `agent-prompts/AGENTS.md` y metadatos del paquete a `v1.2.0` (ampliando la suite de pruebas a 24 casos en 6 módulos).

---

## [1.1.0] - 2026-11-14

### Added
- Flags `--ecosystem` y `--mode {auto,greenfield,brownfield}` en `fspec init` para fijar el perfil técnico en proyectos vacíos sin depender de `-i` o forzar la modalidad Greenfield/Brownfield.
- Flag `--refresh-stack` en `fspec update` (compatible con `--dry-run`) para re-detectar `package.json`/stack real después de inicializar un directorio vacío y sincronizar `.spec/config.yaml` junto con el bloque `<!-- SYNC:TECH_STACK:START/END -->` de `docs/technical/tech-stack.md` sin sobrescribir documentos vivos.
- Heurística `_is_fresh_scaffold()` y campos aditivos `project_state` (`empty`, `scaffold`, `brownfield`) e `is_fresh_scaffold` en `detect_frontend_ecosystem()`, diferenciando un boilerplate recién generado de un proyecto Brownfield real.

### Changed
- `build_profile_context()` ahora asume `TypeScript` (`.tsx`/`.ts`) por defecto en directorios vacíos sin `package.json` ni marcadores exclusivos JavaScript, manteniendo la detección `JavaScript` cuando existe `package.json` sin `tsconfig.json`.
- Actualización de `guides/01-new-projects-greenfield.md` y `guides/04-cli-harnesses-and-contracts.md` documentando los nuevos flags y el flujo optimizado para scaffolds iniciales vs. repositorios vacíos.
- Incremento de versión a `1.1.0` en manifiesto, CLI y plantillas base.

---

## [1.0.1] - 2026-11-14

### Added
- Directorio modular `guides/` con 4 guías operativas por escenario de uso:
  - `guides/01-new-projects-greenfield.md`: flujo recomendado para proyectos nuevos con scaffold (`create-vite`, `create-next-app`, `nuxi`, `ng new`) vs. repositorios totalmente vacíos (*Zero-File Spec-First*), orden de commits para evitar bloqueos de `pre-commit` y Ceremonia de Fundación (`REQ-UI-CORE-001`).
  - `guides/02-existing-projects-brownfield.md`: adopción paso a paso en repositorios existentes (`fspec init`, `fspec bootstrap`, `/ui-bootstrap`, modo `progressive` vs. `full`, expansión *Just-In-Time* y promoción `--from-audit`).
  - `guides/03-daily-workflow-two-speeds.md`: operación diaria del Carril Completo (`MAJOR`/`MINOR`) vs. Fast-Track (`PATCH`) y matriz de comandos por harness.
  - `guides/04-cli-harnesses-and-contracts.md`: referencia técnica completa del CLI, estructura real del framework y del proyecto consumidor, coexistencia en monorepos y contratos `v1.0.0+`.

### Changed
- Reestructuración de `README.md` bajo el patrón Hub & Spoke como portada ejecutiva ligera que enlaza directamente a cada guía de `guides/`, reduciendo la carga cognitiva inicial sin perder profundidad técnica.
- Inclusión de `guides/**` en la distribución fuente (`sdist`) de `pyproject.toml`, manteniendo el paquete instalable `wheel` libre de `guides/` y `examples/`.
- Sincronización de versión `1.0.1` en `pyproject.toml`, CLI y plantillas base.

---

## [1.0.0] - 2026-11-14

### Added
- Proyecto piloto de referencia en `examples/sample-dashboard-ui/` (React + Vite + TypeScript + Tailwind + TanStack Query + MSW + Vitest + Playwright) con `.spec/`, 6 sidecars JSON validados contra `schemas/` y ciclo completo `init -> bootstrap -> req:new -> resolve -> sync -> check` sin advertencias.
- Matriz modular de pruebas en `cli/tests/` dividida en 6 suites (`test_ecosystem_detector.py`, `test_version_extractor.py`, `test_cli_workflow.py`, `test_validator_and_negative.py`, `test_update_and_brownfield.py`, `test_packaging_and_e2e.py`).
- Documentación en `README.md` para instalación remota (`uv tool install`, `pipx`, `uvx`, `uv tool upgrade`), estructura de proyecto consumidor y sección de estabilidad y contratos públicos `v1.0.0`.

### Changed
- Endurecimiento de `cli/frontend_spec/commands/check_cmd.py`: exigencia de `Referencia Funcional` no vacía en requerimientos `REQ-UI-*` no-PATCH (`MAJOR`/`MINOR`), mapeo explícito de `user-flow*.json` y rechazo de archivos `.json` no reconocidos en `.spec/specs/`.
- Actualización de versión a `1.0.0` en `pyproject.toml`, `cli/frontend_spec/__init__.py`, `templates/.spec/config.yaml`, `templates/.spec/docs/backlog/changelog.md`, `templates/.githooks/pre-commit` y `agent-prompts/AGENTS.md`.
- Congelamiento de contratos públicos (CLI, JSON Schemas Draft-07, plantillas y adaptadores multi-harness) bajo SemVer estricto.

### Removed
- Archivo monolítico `cli/tests/test_phase3_cli.py`, reemplazado por la matriz modular de 6 archivos.

---

## [0.4.0] - 2026-11-13

### Added
- **Empaquetado Python Estándar + Hatchling (`pyproject.toml`):** Cero dependencias externas (`dependencies = []`, Python `>=3.9`), scripts de consola `frontend-spec` y `fspec`, inclusión empaquetada de `templates/`, `harnesses/` y `schemas/`, más lanzadores locales `fspec` y `fspec.ps1`.
- **Detectores Multi-Ecosistema y Versionamiento (`cli/frontend_spec/detector/`):**
  - Detección automática para 7 perfiles (`nextjs`, `nuxt`, `sveltekit`, `astro`, `angular`, `vue-vite`, `react-vite`) y fallback Greenfield, identificando estilo (`Tailwind CSS`, `CSS Modules`, `CSS Custom Properties`), librerías de componentes (`Radix`, `Shadcn`, `Vuetify`, etc.), gestión de estado y runners de test (`Vitest`, `Playwright`, `Testing Library`).
  - Extractor de versiones multi-formato (`package.json`, `.spec/config.yaml`, `VERSION`) con soporte SemVer, CalVer y secuencial y guardián anti-downgrade al sincronizar manifiestos.
- **Motor CLI Completo de 7 Subcomandos (`cli/frontend_spec/commands/`):**
  - `init`: inicialización Greenfield/Brownfield, generación de `.spec/config.yaml`, blueprints, 4 módulos `docs/`, `.graphifyignore`, `.gitignore`, harnesses e instalación no destructiva de `.git/hooks/pre-commit`.
  - `update`: actualización idempotente de blueprints, documentos faltantes, bloques delimitados `<!-- FRONTEND-SPEC:START/END -->` (coexistencia segura en monorepos con `backend-spec`), skills por harness y hook `pre-commit`, con soporte `--dry-run`.
  - `bootstrap`: inventario determinista de rutas, componentes UI, archivos de estilos/tokens, mocks/estado y tests, más actualización de `tech-stack.md` y `.spec/bootstrap-report.md` con checkbox preservation y soporte `--reset`/`--mode`.
  - `req:new`: creación interactiva/CLI de requerimientos `REQ-UI-*` (`MAJOR`/`MINOR`/`PATCH`) y promoción desde `AUDIT-UI-*` (`--from-audit`) con detección heurística de FSM/invariantes UI y actualización automática de índices.
  - `sync`: reconstrucción idempotente de tablas en `docs/backlog/index.md` y `docs/functional/index.md` con conteos consistentes.
  - `check`: validación progresiva de artefactos, enlaces relativos, encabezados `artifact_type`, diagramas Mermaid, Rolling Window de `changelog.md` (máximo 3 entradas), validación estructural `.spec/specs/*.json` contra Draft-07 y bloqueo anti-fantasma en `--staged` cuando hay cambios frontend sin `REQ-UI-*` activo.
  - `resolve`: archivado de requerimientos en `changelog.md` aplicando Rolling Window y sincronización segura de versión `--bump` con protección anti-downgrade.
- **Suite de Pruebas CLI (`cli/tests/test_phase3_cli.py`):** 6 pruebas de unidad e integración cubriendo detectores, extractores, ciclo de vida completo, Brownfield/auditoría, coexistencia monorepo con `backend-spec` y bloqueo anti-fantasmas `--staged`.

### Changed
- Normalización interna de cabeceras y metadatos de plantillas a `v0.4.0`.
- Resolución del placeholder `{{HARNESS_INTERVIEW_TRIGGER}}` también en `docs/backlog/versioning-strategy.md` durante `init` y `update`.

---

## [0.3.0] - 2026-11-13

### Added
- Reestructuración distribuible bajo `templates/` separando los activos de desarrollo del propio framework respecto a las plantillas parametrizadas para proyectos consumidores (`{{PROJECT_NAME}}`, `{{ECOSYSTEM_NAME}}`, `{{CURRENT_VERSION}}`, `{{TODAY}}`, `{{HARNESS_INTERVIEW_TRIGGER}}`, `{{HARNESS_QUESTION_STRATEGY}}`).
- Plantillas operativas base para proyectos consumidores: `templates/.gitignore` multi-ecosistema y `templates/.githooks/pre-commit` con bloque gestionado `# FRONTEND-SPEC:START`..`# FRONTEND-SPEC:END`.
- Ocho esquemas formales JSON Schema Draft-07 en `schemas/` compatibles con validador sin dependencias (`type`, `required`, `properties`, `items`, `enum`, `minLength`, `pattern`):
  - `schemas/requirement.schema.json` y `schemas/user-flow.schema.json`
  - `schemas/design/tokens-and-themes.schema.json`
  - `schemas/technical/component-hierarchy.schema.json`, `routing-and-rendering.schema.json`, `data-fetching-and-state.schema.json`, `tech-stack.schema.json` y `deployment-strategy.schema.json`.
- Capa multi-harness en `harnesses/` con bloques gestionados `<!-- FRONTEND-SPEC:START -->`..`<!-- FRONTEND-SPEC:END -->` compatibles en monorepos con `backend-spec`:
  - Antigravity (`harnesses/antigravity/rules/frontend-spec.md`), Claude Code (`harnesses/claude/CLAUDE.md`), Cursor (`harnesses/cursor/rules/frontend-spec.mdc`) y Windsurf (`harnesses/windsurf/.windsurfrules`).
- Once comandos y workflows dedicados con prefijo `/ui-*` para evitar colisiones en monorepos:
  - `templates/.claude/commands/ui-{plan,grill,bootstrap,resolve}.md`
  - `templates/.cursor/commands/ui-{plan,grill,bootstrap}.md`
  - `templates/.windsurf/workflows/ui-{plan,grill,bootstrap,execute}.md`.

### Changed
- Migración limpia de `.spec/`, `.agents/skills/`, `docs/` y `.graphifyignore` desde raíz hacia `templates/.spec/` y `templates/.graphifyignore`.
- Inyección de placeholders `{{HARNESS_INTERVIEW_TRIGGER}}` y `{{HARNESS_QUESTION_STRATEGY}}` en `templates/.spec/skills/{frontend-spec,ui-grill,frontend-bootstrap}/SKILL.md`.
- Actualización de `agent-prompts/AGENTS.md`, `README.md` y `templates/.spec/config.yaml` a `v0.3.0`.

---

## [0.2.0] - 2026-11-13

### Added
- Soporte multi-ecosistema formalizado desde `.spec/config.yaml` y `docs/technical/tech-stack.md` para React/Vite, Next.js, Vue/Nuxt, SvelteKit, Astro y Angular.
- Blueprints faltantes en `.spec/templates/`: `_template_user_flow.md`, `ui-contracts-guidelines.md` (Matriz Heurística FSM e invariantes verificables UI), `_template_routing.md`, `_template_state_contracts.md`, `_template_tech_stack.md`, `_template_deployment.md`, `_template_e2e_test.md` (Playwright + `@axe-core/playwright` + viewports) y `_template_audit_proposals.md`.
- Documentos técnicos y de gobernanza en `docs/`: `routing-and-rendering.md`, `tech-stack.md`, `deployment-strategy.md` y buzón de solo lectura `docs/backlog/audit-proposals.md`.
- Comandos faltantes en `agent-prompts/commands/`: `01_plan_user_flow.md`, `02a_plan_tokens_and_themes.md`, `02b_plan_components_and_routing.md`, `02c_plan_state_and_api.md` y `02d_plan_ui_guarantees_and_deploy.md`.
- Skill `frontend-bootstrap` en `.agents/skills/frontend-bootstrap/SKILL.md` para onboarding Brownfield en 4 fases.
- Archivo `.graphifyignore` adaptado a meta-frameworks frontend, Playwright y artefactos de build.

### Changed
- Migración de `_template_ui_component.md` a YAML Frontmatter estándar con adaptaciones para React, Vue, Svelte y Angular.
- Actualización de `_template_design_tokens.md` y `docs/design/tokens-and-themes.md` con variables CSS ejecutables, elevación, `z-index`, breakpoints, `prefers-reduced-motion` y mapeo Tailwind/`shadcn-ui`.
- Enriquecimiento de `_template_ui_test.md` con ejemplos multi-ecosistema y auditoría `vitest-axe`.
- Adición de marcadores `<!-- SYNC:...:START/END -->`, tablas de historial Rolling Window (máx. 3 filas) y guía detallada de Dos Velocidades en `docs/`.
- Expansión integral de `AGENTS.md`, `03_create_requirement.md`, `04_execute_requirement.md` y las 5 skills originales (`.agents/skills/`) con reglas de diagnóstico `/diagnose`, `/code-review`, seguridad XSS/CSP, Web Vitals, RFC 7807 e `Idempotency-Key`.

---

## [0.1.0] - 2026-11-13

### Added
- Inicialización del repositorio `frontend-spec` con estructura conceptual base (`.spec/`, `.agents/skills/`, `docs/`, `agent-prompts/`).
- Incorporación local de directivas de `frontend-design`, `theme-factory`, `webapp-testing`, `ui-grill` y `frontend-spec`.
- Normalización de línea base SemVer 2.0.0, configuración de Git y `.gitignore` multi-ecosistema.
