---
description: "Implementa un requerimiento REQ-UI-* aprobado de docs/backlog/pending.md respetando fronteras, tokens, FSM y verificacion a11y/E2E."
---

# /ui-resolve — Ejecucion de Requerimiento UI Aprobado

Objetivo: Implementar el requerimiento `$ARGUMENTS` previamente aprobado en `docs/backlog/pending.md`.

**Autonomia Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autonoma en cada punto de control.

## Guardias Previas a Codificar

1. Verifica que el `REQ-UI-*` exista en `docs/backlog/pending.md`, este aprobado por el usuario y enumere explicitamente **Fronteras y Artefactos** (`[NEW]`, `[MODIFY]`, `[DELETE]`).
   - **Carril Completo (`MAJOR`/`MINOR`):** `1.` Entrevista -> `2.` Enriquecer/Crear `UF-*` + tokens/tecnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/ui-plan` (Aprobacion).
   - **Carril Fast-Track (`PATCH`):** `1.` Bloque compacto en `pending.md` + `fspec sync` -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresion en rojo -> `3.` Confirmacion breve.
   Si falta especificacion o aprobacion, detente y ejecuta `/ui-plan`.
2. **PROHIBIDO** modificar archivos fuera de las fronteras declaradas en el requerimiento o alterar `docs/backlog/audit-proposals.md`.

## Tramo Comun de Ejecucion y Cierre (Pasos 7-12)

- **Paso 7 — Implementacion UI acotada a `Fronteras y Artefactos`:**
  - Si el hook `PreToolUse` bloquea una edicion, registra o actualiza el `REQ-UI-*` y su version SemVer en `pending.md`; nunca evadas el hook.
  - Consume unicamente semantic design tokens de `docs/design/tokens-and-themes.md` (cero valores CSS quemados, soporte modo claro y oscuro).
  - Implementa la maquina de estados (FSM), manejo de errores RFC 7807 (`400`/`401`/`403`/`409`/`422`/`429`/`5xx`), `Idempotency-Key` en mutaciones criticas, proteccion XSS y restauracion de foco.
- **Paso 8 — Verificacion en bucle hasta 100% en verde:**
  - Ejecuta typecheck, lint, build, tests unitarios (Vitest/Jest + `testing-library` + `axe-core`, 0 violaciones WCAG AA) y E2E Playwright en `390x844` y `1440x900` cuando aplique en bucle hasta 100% en verde; si fallan, vuelve al paso 7.
- **Paso 9 — `/code-review` + Checklist `Pre-Resolve` + criterios `[x]`:**
  - Ejecuta `/code-review` del diff comprobando ausencia de CSS quemado, code smells y XSS.
  - Atiende el **Checklist `Pre-Resolve`**: enriquece o confirma docs vivos funcionales (`UF-*`), diseno (`docs/design/tokens-and-themes.md`) y tecnicos impactados manteniendo `<= 3` filas en `## Historial de Revisiones`, o declara `Sin impacto`.
  - Marca `[x]` los criterios de aceptacion en `docs/backlog/pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
- **Paso 10 — `fspec sync && fspec check` + Graphify condicional:**
  - Ejecuta `fspec sync && fspec check` (y `--security` si se modificaron dependencias o `REQ-UI-SEC-*`).
  - Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) esta disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no esta disponible, omitelo sin bloquear el cierre.
- **Paso 11 — Resolucion por CLI:**
  - Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la version del hito). Nunca archives manualmente en `changelog.md`.
- **Paso 12 — Confirmacion de cierre:**
  - Confirma `pending.md` limpio y archivado en `docs/backlog/changelog.md` (con validacion automatica del hook `Stop` al cerrar el turno).
