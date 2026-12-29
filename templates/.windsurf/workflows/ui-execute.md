---
description: "Implementa un REQ-UI-* aprobado en docs/backlog/pending.md respetando fronteras, tokens simetricos, FSM y tests a11y/E2E."
---

# /ui-execute — Implementacion de Requerimiento UI Aprobado (Windsurf)

**Autonomia Operativa del Agente:** El usuario nunca necesita conocer ni ejecutar manualmente `fspec req:new`, `fspec sync`, `fspec check` ni `fspec resolve`; el agente ejecuta el CLI de forma autonoma en cada punto de control.

## Guardias Previas a Codificar
- Verifica que el `REQ-UI-*` exista en `docs/backlog/pending.md`, este aprobado y declare **Fronteras y Artefactos** (`[NEW]`, `[MODIFY]`, `[DELETE]`).
  - **Carril Completo (`MAJOR`/`MINOR`):** `1.` Entrevista -> `2.` Enriquecer/Crear `UF-*` + tokens/tecnicos -> `3.` Registrar `REQ-UI-*` en `pending.md` (`--with-change-spec`) -> `4.` Pruebas *Spec-First* (en rojo) -> `5.` `fspec sync && fspec check` -> `6.` Gatekeeper `/ui-plan` (Aprobacion).
  - **Carril Fast-Track (`PATCH`):** `1.` Bloque compacto en `pending.md` + `fspec sync` -> `2.` `/diagnose` (o `gh` + auditor local) + test de regresion en rojo -> `3.` Confirmacion breve.
  Si falta especificacion o aprobacion, detente y ejecuta `/ui-plan`.
- Prohibido modificar archivos fuera de fronteras o editar `docs/backlog/audit-proposals.md`.

## Tramo Comun de Ejecucion y Cierre (Pasos 7-12)
- **Paso 7 — Implementacion UI acotada a `Fronteras y Artefactos`:** Si el hook `PreToolUse` bloquea una edicion, registra o actualiza el `REQ-UI-*` y su version SemVer en `pending.md`; nunca evadas el hook. Usa exclusivamente semantic design tokens de `docs/design/tokens-and-themes.md` (modo claro y oscuro), FSM e invariantes, mapeo RFC 7807, cabecera `Idempotency-Key` en mutaciones criticas, prevencion XSS y restauracion de foco.
- **Paso 8 — Verificacion en bucle hasta 100% en verde:** Ejecuta lint, typecheck, build, tests unitarios (Vitest/Jest + `axe-core`) y Playwright E2E (`390x844`, `1440x900`) cuando corresponda en bucle hasta 100% en verde; si fallan, vuelve al paso 7.
- **Paso 9 — `/code-review` + Checklist `Pre-Resolve` + criterios `[x]`:** Ejecuta `/code-review` del diff, atiende el **Checklist `Pre-Resolve`** (enriquecer docs vivos funcionales `UF-*`, diseno `tokens-and-themes.md` y tecnicos impactados manteniendo `<= 3` filas en `## Historial de Revisiones`, o declarar `Sin impacto`), y marca `[x]` los criterios en `pending.md` (y `status: Completado` en `docs/backlog/changes/<REQ-ID>.md` si aplica).
- **Paso 10 — `fspec sync && fspec check` + Graphify condicional:** Ejecuta `fspec sync && fspec check` (y `--security` si cubre dependencias o `REQ-UI-SEC-*`). Si existe `graphify-out/` y la CLI `graphify` (o la skill `/graphify`) esta disponible en el entorno, ejecuta `graphify update` respetando `.graphifyignore`; si no esta disponible, omitelo sin bloquear el cierre.
- **Paso 11 — Resolucion por CLI:** Ejecuta `fspec resolve <REQ-UI-ID>` (añadiendo `--bump` solo al completar la version del hito). Nunca archives manualmente en `changelog.md`.
- **Paso 12 — Confirmacion de cierre:** Confirma `pending.md` limpio y archivado en `docs/backlog/changelog.md` (con validacion automatica del hook `Stop` al cerrar el turno).
