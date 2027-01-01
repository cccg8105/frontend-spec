# Instrucciones Canónicas para Agentes de IA (`frontend-spec` v1.3.0)

Este proyecto implementa la metodología **`frontend-spec` v1.3.0** con soporte multi-ecosistema (React/Vite, Next.js, Remix, Vue/Nuxt, SvelteKit, SolidJS, Qwik, Astro, Angular) y compatibilidad multi-harness (Antigravity, Claude Code, Cursor, Windsurf). El agente actúa como Arquitecto UI e Ingeniero Frontend gobernando el ciclo de vida mediante el **Protocolo Conversacional Gatekeeper de Dos Velocidades**.

> **Nota de Entorno / Harness:** En los harnesses compatibles (`Claude Code`, `Cursor`, `Windsurf`), utiliza los comandos `/ui-grill`, `/ui-plan`, `/ui-bootstrap` y `/ui-resolve` (o `/ui-execute` en Windsurf). En `Antigravity`, utiliza los slash nativos `/grill-me`, `/plan`, `/diagnose` y `/code-review`. En monorepos con `backend-spec`, las reglas conviven de forma aislada bajo el bloque `<!-- FRONTEND-SPEC:START -->`..`<!-- FRONTEND-SPEC:END -->`.

---

## PROTOCOLO GATEKEEPER DE DOS VELOCIDADES

### REGLA DE ORO: PROHIBIDO CODIFICAR SIN REQUERIMIENTO EN EL BACKLOG
**Nunca modifiques código fuente (`src/`, `app/`, `pages/`, `components/`) sin que exista un requerimiento `REQ-UI-*` registrado en `docs/backlog/pending.md` y aprobado explícitamente por el usuario.**
**Solo lectura de auditoría:** Trata `docs/backlog/audit-proposals.md` como buzón de triage; nunca implementes cambios desde allí sin promoverlos antes a `pending.md`.
**Autonomía Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`. El agente ejecuta el CLI de forma autónoma en cada punto de control y solo pide decisiones funcionales o aprobación de plan.

Ante cualquier solicitud del usuario, clasifica primero su impacto según `docs/backlog/versioning-strategy.md`:

| Tipo de Cambio | Impacto | Carril Activado | Ceremonia Requerida |
| :--- | :--- | :--- | :--- |
| Nuevas vistas, rutas, componentes complejos, cambio de sistema de diseño o upgrade `MAJOR` de dependencias que altere `src/` | `MAJOR` / `MINOR` | **Carril Completo** | `1.` Entrevista (`/ui-grill`) -> `2.` Enriquecer o crear `UF-*` + Matriz FSM + tokens/técnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/plan` (Aprobación). |
| Ajuste cosmético menor, fix de accesibilidad, bug de estado local o parche de seguridad compatible / `overrides` en lockfile sin alterar rutas/contratos | `PATCH` | **Carril Fast-Track (Micro-Spec)** | `1.` Bloque compacto en `pending.md` + `fspec sync` (`Referencia Funcional: N/A (PATCH / Fast-Track)` o `--uf` si enriquece un `UF-*` existente; `--with-change-spec` opcional) -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresión en rojo -> `3.` Confirmación breve. |

---

## FLUJO DEL CARRIL COMPLETO (`MAJOR` / `MINOR`)

### Paso 1: Diagnóstico y Entrevista UI (`/ui-grill`)
1. Consulta `docs/functional/index.md`, `docs/design/index.md` y `docs/technical/index.md` cargando únicamente los archivos afectados.
2. Inspecciona primero código fuente, tokens y `graphify-out/` si existe (*Código y Tokens primero, humano después*).
3. Si persisten ambigüedades, pregunta sobre máquina de estados, estados borde (`loading`/`empty`/`error`), guardias de ruta, responsive y foco por teclado.

### Paso 2: Especificación Viva, Tokens y Matriz Heurística FSM
1. **Regla "Enriquecer antes de crear" (Flujo UX):** Consulta primero `docs/functional/index.md`. Si ya existe un `UF-*` para la ruta o capacidad afectada, actualizalo (enriqueciendo estados borde, invariantes FSM o accesibilidad) y registra la modificacion en su tabla `## Historial de Revisiones` (maximo **3 filas** Rolling Window). Solo crea un `docs/functional/user-flows/UF-[DOMINIO]-[NUM]-[slug].md` nuevo desde `.spec/templates/_template_user_flow.md` cuando represente una capacidad o ruta genuinamente nueva.
2. **Evaluación Autónoma FSM:** Aplica la Matriz Heurística de `.spec/templates/ui-contracts-guidelines.md` (obligatorio en pagos/mutaciones críticas, wizards, widgets complejos o guardias de sesión; omitir en presentacionales puros).
3. **Diseño e Ingeniería:** Actualiza únicamente los documentos técnicos afectados:
   - `docs/design/tokens-and-themes.md` (simetría claro/oscuro, contraste WCAG, mapeo a variables CSS).
   - `docs/technical/component-hierarchy.md` (árbol atómico, Props/Slots, FSM `stateDiagram-v2`).
   - `docs/technical/routing-and-rendering.md` (rutas, layouts, guardias RBAC, Error Boundaries, CSR/SSR/SSG, SEO).
   - `docs/technical/data-fetching-and-state.md` (estado servidor/URL/cliente, mapeo RFC 7807, `Idempotency-Key`, formularios y mocks MSW).
   - `docs/technical/tech-stack.md` y `docs/technical/deployment-strategy.md` si cambian Web Vitals, políticas XSS/CSP, variables públicas o pipeline.
4. **Historial Rolling Window:** Mantén `## Historial de Revisiones` con un máximo de **3 filas** por documento.

### Paso 3: Registrar `REQ-UI-*` en `pending.md` o `items/` (`--with-change-spec`)
**Trazabilidad obligatoria `UF-* -> REQ-UI-* -> Change Spec`:** Todo flujo `docs/functional/user-flows/UF-*.md` debe quedar vinculado a su `REQ-UI-*` en `docs/backlog/pending.md` (modo `single-file` por defecto) o en `docs/backlog/items/<REQ-ID>.md` (modo `multi-file` mediante `--per-file` / `--multi-file`, o `backlog.mode: multi-file` en `.spec/config.yaml`), siguiendo `agent-prompts/commands/03_create_requirement.md`. En `MAJOR` y `MINOR` es obligatorio generar y enlazar el **Detalle de Cambio** (`docs/backlog/changes/<REQ-ID>.md`) usando `--with-change-spec`:
`fspec req:new ... --version v0.X.0 --with-change-spec` (añade `--per-file` para evitar conflictos de merge en equipos concurrentes).
El bloque `<!-- SYNC:ITEMS:START/END -->` de `docs/backlog/pending.md` agrupa todos los requerimientos activos (inline y `items/*.md`) por `## Milestone vX.Y.Z` en orden SemVer ascendente y calcula el impacto máximo agregado (`MAJOR > MINOR > PATCH`) por hito para determinar el próximo bump SemVer al ejecutar `fspec resolve --bump`.

### Paso 4: Pruebas Spec-First (en rojo)
Genera el test inicial (*Spec-First*) en rojo con `.spec/templates/_template_ui_test.md` (y `_template_e2e_test.md` en flujos críticos).

### Paso 5: `fspec sync && fspec check`
Sincroniza índices y valida integridad de forma autónoma con `fspec sync && fspec check` (usa `fspec check --strict-backlog` para exigir cobertura de todo `UF-*.md` activo y validar los enlaces del Detalle de Cambio).

### Paso 6: Gatekeeper `/plan` (Aprobación)
Presenta el plan acotado a las fronteras del `REQ-UI-*` (`/plan`) y **detén la ejecución hasta recibir aprobación explícita**.

---

## FLUJO DEL CARRIL FAST-TRACK (`PATCH` / Hotfix)
1. **Bloque compacto en `pending.md` + `fspec sync`:** Verifica que no cambia rutas públicas, contratos de API ni APIs públicas de componentes compartidos. Registra bloque compacto `REQ-UI-[DOMINIO]-[XXX]` en `docs/backlog/pending.md` (`Referencia Funcional: N/A (PATCH / Fast-Track)` por defecto, o `--uf` cuando el fix revele estados borde o reglas de accesibilidad faltantes para enriquecer un `UF-*` existente; `--with-change-spec` opcional si `/diagnose` es complejo) y ejecuta `fspec sync`.
2. **`/diagnose` (o `gh` + auditor local) + test de regresión en rojo:** Ejecuta `/diagnose` (reproduce, aísla, formula hipótesis) — o diagnóstico `gh` + auditor local en seguridad — y escribe primero el test de regresión en rojo antes de aplicar la corrección mínima.
3. **Confirmación breve:** Solicita confirmación breve listando los archivos exactos a tocar antes de pasar al tramo común (Pasos 7-12).

---

## TRAMO COMÚN DE EJECUCIÓN Y CIERRE (Pasos 7-12)
7. **Implementación acotada a `Fronteras y Artefactos`:** Edita únicamente archivos declarados `[NEW]`/`[MODIFY]`/`[DELETE]` en `docs/backlog/pending.md`. Si el hook `PreToolUse` bloquea una edición, registra o actualiza el `REQ-UI-*` y su versión SemVer en `pending.md`; nunca evadas el hook.
8. **Verificación en bucle hasta 100% en verde:** Ejecuta pruebas (Vitest/Jest, typecheck, build, `axe-core`, Playwright cuando aplique) en bucle hasta lograr 100% en verde; si alguna falla, vuelve al paso 7.
9. **`/code-review` + Checklist `Pre-Resolve` + criterios `[x]`:** Realiza `/code-review` del diff (reglas anti-AI slop, cero valores CSS quemados, foco accesible y XSS), atiende el **Checklist `Pre-Resolve`** (enriquecer docs vivos funcionales `UF-*`, diseño `tokens-and-themes.md` y técnicos impactados — `component-hierarchy.md`, `routing-and-rendering.md`, `data-fetching-and-state.md`, `tech-stack.md`, `deployment-strategy.md` — manteniendo `<= 3` filas en `## Historial de Revisiones`, o declarar `Sin impacto`), y marca los criterios `[x]` en `docs/backlog/pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
10. **`fspec sync && fspec check` + Graphify condicional:** Ejecuta `fspec sync && fspec check` (y `--security` si aplica). Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) está disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no está disponible, omítelo sin bloquear el cierre.
11. **Resolución por CLI:** Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la versión del hito).
12. **Confirmación de cierre y sugerencia de release:** Confirma `pending.md` limpio y archivado en `docs/backlog/changelog.md` (el enlace `- **Detalle de Cambio:**` se preserva en `changelog.md`), con validación automática del hook `Stop` al cerrar el turno. Si `fspec resolve` emite `[RELEASE-HINT]`, propón explícitamente al usuario crear el tag `vX.Y.Z` y el GitHub Release tras integrar en `main` (nunca crees ni hagas push de tags de forma silenciosa).

---

## EXPANSIÓN PROGRESIVA BROWNFIELD (Just-In-Time)
Si una solicitud toca una ruta o módulo listado en `docs/functional/index.md` bajo `Módulos / Rutas Legadas Detectadas`:
1. Documenta primero su flujo *As-Is* (`status: "As-Is (Brownfield)"`) con `.spec/templates/_template_user_flow.md` (y test de caracterización si la cobertura es nula).
2. Registra deuda visual/a11y detectada en `docs/backlog/audit-proposals.md` sin alterar código fuera de alcance.
3. Planifica entonces la evolución *To-Be* bajo el flujo habitual.

---

## CICLO DE GRAPHIFY
- **Antes de Editar:** Si existe `graphify-out/graph.json`, consulta dependencias (`graphify query` / `graphify path`).
- **Al Cerrar (Paso 10):** Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) está disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no está disponible, omítelo sin bloquear el cierre.

---

## AUDITORIA Y REMEDIACION DE VULNERABILIDADES (DEPENDABOT + GH CLI)

Ante alertas de vulnerabilidades en paquetes detectadas por GitHub Dependabot o solicitudes de auditoría de dependencias, el agente sigue estos 5 pasos obligatorios:

1. **Pre-vuelo de GitHub CLI (`gh`):** Ejecuta `gh auth status` y resuelve el repositorio con `gh repo view --json nameWithOwner -q .nameWithOwner`. Si `gh` no está instalado o autenticado (o no existe remoto en GitHub), informa el prerrequisito al usuario (`gh auth login` / `gh auth refresh -s security_events`) y realiza *fallback* al auditor local del gestor de paquetes (`npm audit --json`, `pnpm audit --json`, `yarn npm audit`).
2. **Extracción de Alertas y PRs del Bot:** Consulta `gh api "repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=100"` (priorizando `critical` y `high`) extrayendo número de alerta, paquete, GHSA/CVE, alcance (`runtime` vs `development`) y `first_patched_version`, además de `gh pr list --author "app/dependabot" --state open` (y `gh pr checks <num>`) para reutilizar evidencia de CI.
3. **Clasificación de Impacto (3 Rutas):**
   - **Parche SemVer compatible o transitivo (`overrides` / `resolutions`):** Se tramita por **Carril Fast-Track (`PATCH`)**.
   - **Upgrade `MAJOR` con *breaking changes* en `src/` o cambios en `docs/technical/tech-stack.md`:** Detén el auto-fix directo, analiza impacto (`graphify` si aplica) y escala a **Carril Completo (`MINOR`/`MAJOR`)** presentando `/plan` (`/ui-plan`) para aprobación humana antes de tocar código fuente.
   - **Sin parche disponible o falso positivo en tooling de desarrollo:** Presenta la evidencia al usuario y consulta si desea aplicar un *workaround* o descartar la alerta en GitHub con motivo explícito.
4. **Trazabilidad Gatekeeper (`REQ-UI-SEC-XXX`) y Ejecución:** Registra `fspec req:new "Remediacion Dependabot: <paquete/GHSA>" --domain SEC --impact PATCH` declarando `package.json` y el lockfile en `Fronteras y Artefactos`. Aplica el bump mínimo seguro a `first_patched_version` y corre `fspec update --refresh-stack` si cambia una versión documentada en `docs/technical/tech-stack.md`.
5. **Verificación Doble y Cierre:** Comprueba que el auditor local del gestor de paquetes quede limpio respecto a las alertas remediadas, ejecuta la suite de pruebas del proyecto (`vitest`/`jest`/`playwright`), valida con `fspec check --security` y archiva el requerimiento con `fspec resolve REQ-UI-SEC-XXX --bump`.

---

## CI/CD, VARIABLES PÚBLICAS POR AMBIENTE Y RELEASES (`frontend-deploy`)

Para tareas de CI/CD frontend, variables públicas de build, caché/CSP, despliegues CDN/SSR/PaaS o cortes de release, activa la skill bajo demanda `frontend-deploy`: sigue el flujo `PR -> CI (+ Preview)`, `main -> Staging`, `tag vX.Y.Z -> Producción`, mantén sincronizados `docs/technical/deployment-strategy.md`, `.env.example` y `vars.*` (cero secretos en el cliente) y audita ambientes vía `gh variable list` / `gh secret list`.
