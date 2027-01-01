# Reglas Operativas del Repositorio — frontend-spec

Estas reglas aplican a cualquier agente de IA o colaborador que modifique el repositorio del framework `frontend-spec`:

1. **Ciclo Git Automático por Bloque de Cambios:**
   - **Prohibido** editar o commitear bloques nuevos de trabajo directamente sobre `main`.
   - **Al iniciar un bloque de cambios (automático, sin esperar recordatorio):** antes de crear o editar el primer archivo, sincroniza `main` (`git checkout main` y `git pull origin main` si hay remoto) y crea automáticamente una rama nueva descriptiva (`feat/...`, `fix/...`, `chore/...`) desde `main`.
   - **Al cerrar el bloque de cambios (automático tras verificar):** una vez pasadas todas las pruebas (`python -m unittest discover -s cli/tests -v`) y `python scripts/bump_version.py --check`, actualiza `CHANGELOG.md` (`## [Unreleased]`) y realiza automáticamente el `git add` + `git commit` local en esa rama con *Conventional Commits*.
   - **Publicación (`git push` / Pull Request):** no ejecutes `git push` ni abras PR automáticamente; espera indicación explícita del usuario para publicar hacia GitHub.

2. **Actualización Obligatoria de `CHANGELOG.md`:**
   - Todo bloque de cambios debe registrar sus modificaciones bajo `## [Unreleased]` en `CHANGELOG.md` siguiendo *Keep a Changelog* (`Added`, `Changed`, `Fixed`, `Removed`).
   - Al realizar un corte de versión (`vX.Y.Z`), mueve los elementos de `## [Unreleased]` a `## [X.Y.Z] - YYYY-MM-DD`.

3. **Versionamiento SemVer 2.0.0 (`scripts/bump_version.py` y `pyproject.toml`):**
   - El framework se adhiere estrictamente a **Semantic Versioning 2.0.0** (`MAJOR.MINOR.PATCH` y pre-releases `-alpha.N`, `-beta.N`, `-rc.N`).
   - Es obligatorio actualizar `version` en `pyproject.toml` junto con el resto de referencias versionadas usando únicamente:
     ```bash
     python scripts/bump_version.py <X.Y.Z>
     ```
     (Nunca edites versiones manualmente en un solo archivo).
   - Antes de confirmar cambios o hacer merge a `main`, ejecuta:
     ```bash
     python scripts/bump_version.py --check
     ```

4. **Integridad y Estilo:**
   - No utilices emojis en archivos del repositorio ni en mensajes de commit.
   - Respeta los contratos públicos de `schemas/`, `templates/`, `harnesses/` y el CLI `frontend-spec`.
