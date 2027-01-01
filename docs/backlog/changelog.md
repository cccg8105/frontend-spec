# Historial de Requerimientos y Releases — frontend-spec

> Este documento contiene el registro inmutable de requerimientos completados y liberados en el repositorio del framework `frontend-spec`.

---

## Release v1.3.0 - Línea Base de Backlog Interno

- **`[INIT]` Adopción de backlog interno `docs/backlog/` en `frontend-spec` v1.3.0**
  - Gobernanza de requerimientos internos con soporte `single-file` y `--per-file` (`docs/backlog/items/*.md`), consolidación `SYNC:ITEMS` e integración con `CHANGELOG.md` y `scripts/bump_version.py`.

---

## Release v1.4.0 (Actualizado: 2027-01-01)

### [REQ-UI-CORE-001] Sugerencia de tags y GitHub Releases al cerrar hitos
- **Fecha de Resolución:** `2027-01-01`
- **Prioridad:** P1
- **Tipo:** Feature (MINOR)
- **Versión Objetivo:** `v1.4.0`
- **Referencia Funcional:** `N/A (CLI / Agent Guidance)`
- **Referencia Técnica:** `cli/frontend_spec/commands/resolve_cmd.py`, `agent-prompts/AGENTS.md`, `agent-prompts/commands/04_execute_requirement.md`, `guides/03-daily-workflow-two-speeds.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `cli/frontend_spec/commands/resolve_cmd.py` [MODIFY]
  - `agent-prompts/AGENTS.md` [MODIFY]
  - `agent-prompts/commands/04_execute_requirement.md` [MODIFY]
  - `guides/03-daily-workflow-two-speeds.md` [MODIFY]
  - `cli/tests/test_release_hint.py` [NEW]

#### Criterios de Aceptación:
- [x] Emitir `[RELEASE-HINT]` en `resolve_cmd.py` cuando `--bump` se pasa o no quedan requerimientos activos en la versión objetivo SemVer `vX.Y.Z`, o `[INFO]` con los restantes en caso contrario.
- [x] Actualizar `AGENTS.md`, `04_execute_requirement.md` y `03-daily-workflow-two-speeds.md` para proponer al usuario crear el tag y GitHub Release tras mergear a `main` sin crear ni pushear tags silenciosamente.
- [x] Añadir `cli/tests/test_release_hint.py` y verificar suite completa y `bump_version.py --check` en verde.
