# frontend-spec v1.3.0

> **Framework y CLI de Especificación Viva para Ingeniería Frontend Multi-Ecosistema asistida por Agentes de IA (Spec-Driven Frontend)**

`frontend-spec` es la contraparte frontend de `backend-spec`. Estructura la colaboración entre desarrolladores y agentes de IA en aplicaciones web (**React/Vite, Next.js, Remix, Vue/Nuxt, SvelteKit, SolidJS, Qwik, Astro y Angular**) para erradicar el *"vibe coding"* mediante cinco pilares:

1. **Multi-Ecosistema con Abstracción Única:** Contratos portables de flujos, componentes (`Props`/Slots/FSM/Storybook CSF 3.0), rutas y testing.
2. **Diseño Intencional Anti-AI Slop:** Tipografía con carácter, paleta acotada, asimetría espacial y respeto a `prefers-reduced-motion`.
3. **Tokens Ejecutables Claro/Oscuro + W3C DTCG:** Paleta simétrica, exportación estandarizada `*.tokens.json` (`fspec sync --export-tokens`) y bloqueo opcional de hexadecimales quemados (`fspec check --strict-tokens`).
4. **Contratos Draft-07, Seguridad y Puente Backend:** Validación sin dependencias (`schemas/`) para flujos UX, RFC 7807, `Idempotency-Key`, MSW, Web Vitals, XSS/CSP y diagnóstico de vulnerabilidades de Dependabot con GitHub CLI (`gh` / `fspec check --security`).
5. **Gatekeeper de Dos Velocidades, Defensa en Profundidad (3 Capas) y Modelo de 3 Capas:** Rigor completo para cambios `MAJOR`/`MINOR` (con Detalle de Cambio obligatorio `--with-change-spec`), carril ligero *Fast-Track* para `PATCH` (capaz de enriquecer flujos `UF-*` existentes vía `--uf`) y protección en tres capas (`PreToolUse` -> `pre-commit` -> CI) con adaptadores para **Antigravity, Claude Code, Cursor y Grok Build** configurable con `hooks.pre_tool_use_mode: deny|ask|off` en `.spec/config.yaml`.

### Matriz Multi-Harness de Guardrails `PreToolUse` y `Stop`

El hook **`Stop`** (`spec_stop_check.py`) viene habilitado por defecto (`hooks.stop_check_enabled: true` en `.spec/config.yaml`) y ejecuta `fspec check --dir <project_root>` (sin `--strict-backlog`) al cerrar el turno, con **guardia anti-bucle estricta** (máximo 1 auto-continuación por turno) y comportamiento *fail-open*.

| Harness | Configuración Gestionada | Flag `--format` | `PreToolUse` | `Stop` (si `fspec check` falla) |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `.agents/hooks.json` | `antigravity` *(default)* | Exit `0`, `{"decision", "reason"}` | Exit `0`, `{"decision": "continue", "reason"}` |
| **Claude Code** | `.claude/settings.json` *(merge seguro)* | `claude` | Exit `0`, `{}` o `hookSpecificOutput` | Exit `0`, `{"decision": "block", "reason"}` |
| **Cursor** | `.cursor/hooks.json` *(merge seguro)* | `cursor` | Exit `0`, `{"permission", "user_message", "agent_message"}` | Exit `0`, `{"followup_message"}` |
| **Grok Build** | `.grok/hooks/frontend-spec-backlog-guard.json` | `grok` | Exit `0` en `allow`/`ask`; `stderr` + exit `2` en `deny` (`/hooks-trust`) | `stderr` + exit `2` |

---

## Arquitectura Documental de 3 Capas y Dos Velocidades

```mermaid
flowchart LR
    L1["Capa 1: Documentos Vivos (docs/functional, design, technical)"] -->|"Referencia Funcional y Tecnica"| L2["Capa 2: Backlog y Fronteras (docs/backlog/pending.md y changelog.md)"]
    L2 -->|"--with-change-spec"| L3["Capa 3: Detalle de Cambio (docs/backlog/changes/REQ-UI-*.md)"]
    L3 -->|"Checklist Pre-Resolve y Delta"| L1
```

```mermaid
flowchart TD
    S["Solicitud de Cambio UI"] --> Q{"Impacto MAJOR / MINOR?"}
    Q -->|"Si (Carril Completo)"| F1["Consultar docs/functional/index.md -> Enriquecer o crear UF-*"]
    F1 --> F2["fspec req:new --with-change-spec -> Plan /ui-plan"]
    F2 --> EXEC["Implementar en Fronteras + Tests Unit/a11y/E2E"]
    Q -->|"No (PATCH Fast-Track)"| P1["fspec req:new --impact PATCH (con --uf si enriquece UF-*)"]
    P1 --> P2["/diagnose + Regresion en rojo -> Confirmacion breve"]
    P2 --> EXEC
    EXEC --> CHK["fspec check + Checklist Pre-Resolve (UF-* y Docs Tecnicos)"]
    CHK --> RES["fspec resolve REQ-UI-* --bump"]
```

Regla operativa clave: **Enriquecer antes de crear** (`docs/functional/index.md` -> actualizar `UF-*` existente cuando aplique manteniendo `## Historial de Revisiones` `<= 3` filas; en `PATCH`, usar `--uf` si el fix revela estados borde o reglas de accesibilidad faltantes).

---

## Prerrequisitos e Instalación Rápida

Antes de instalar y operar `frontend-spec`, asegúrate de contar con los siguientes prerrequisitos en tu entorno:

- **Python `>=3.9`** (solo biblioteca estándar; sin dependencias externas en tiempo de ejecución).
- **GitHub CLI (`gh`)** instalado y autenticado (`gh auth login` con acceso a alertas de seguridad `security_events`), **prerrequisito** para el diagnóstico y remediación asistida de vulnerabilidades de Dependabot (`fspec check --security` y protocolos de seguridad del agente).

```bash
uv tool install git+https://github.com/cccg8105/frontend-spec.git
```

Consulta [`guides/04-cli-harnesses-and-contracts.md`](guides/04-cli-harnesses-and-contracts.md) para instalar GitHub CLI (`gh`), opciones con `pipx`/`uvx`, actualización con `fspec update` o instalación local editable.

---

## Guías por Escenario de Uso

Elige la guía operativa según el estado actual de tu repositorio:

| Escenario | Punto de Partida | Guía Paso a Paso |
| :--- | :--- | :--- |
| **1. Proyecto Nuevo con Scaffold** *(Recomendado)* | Acabas de crear la app con `create-vite`, `create-next-app`, `nuxi` o `ng new`. | [Guía 01 — Sección A: Nuevo con Scaffold](guides/01-new-projects-greenfield.md#escenario-a-repositorio-nuevo-con-scaffold) |
| **2. Repositorio Totalmente Vacío** (*Zero-File*) | Carpeta vacía donde diseñas flujos UX, tokens y contratos antes de instalar código. | [Guía 01 — Sección B: Repositorio Vacío](guides/01-new-projects-greenfield.md#escenario-b-repositorio-totalmente-vacio) |
| **3. Repositorio Existente (*Brownfield*)** | Aplicación en desarrollo o producción que adoptará el framework con `fspec bootstrap`. | [Guía 02 — Adopción en Repositorios Existentes](guides/02-existing-projects-brownfield.md) |
| **4. Flujo de Trabajo Diario** | Operación cotidiana del Carril Completo (`MAJOR`/`MINOR`), Fast-Track (`PATCH`) y harnesses. | [Guía 03 — Flujo Diario de Dos Velocidades](guides/03-daily-workflow-two-speeds.md) |

---

## Referencia Técnica y Recursos

* **[Guía 04: CLI, Harnesses, Estructura y Contratos (`v1.0.0+`)](guides/04-cli-harnesses-and-contracts.md):** Catálogo de los 7 subcomandos (`init`, `update`, `bootstrap`, `req:new`, `sync`, `check`, `resolve`), estructura del repositorio y del proyecto consumidor, coexistencia en monorepos (`FRONTEND-SPEC:START/END`), los 8 JSON Schemas Draft-07 y contratos congelados.
* **[Proyecto Piloto (`examples/sample-dashboard-ui/`)](examples/sample-dashboard-ui/):** Referencia completa en React + Vite + TypeScript + Tailwind CSS + TanStack Query + MSW + Vitest + Playwright validada sin advertencias con `fspec check`.
* **[Historial de Versiones (`CHANGELOG.md`)](CHANGELOG.md):** Registro SemVer 2.0.0 del framework (`v0.1.0` -> `v1.3.0`).
