import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from frontend_spec.commands.sync_index_cmd import (
    collect_active_requirements,
    render_pending_items_block,
)
from frontend_spec.validator.schema_validator import (
    count_rolling_history_rows,
    extract_design_tokens_summary,
    extract_requirement_data,
    extract_user_flow_data,
    load_json_schema,
    parse_yaml_frontmatter,
    scan_burned_hex_tokens,
    validate_against_schema,
    validate_w3c_tokens_dict,
)

FRONTEND_SOURCE_EXTENSIONS = {
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".mts",
    ".vue",
    ".svelte",
    ".astro",
    ".html",
    ".css",
    ".scss",
    ".sass",
    ".less",
}

NON_SOURCE_PREFIXES = (
    "docs/",
    ".spec/",
    "tests/",
    "test/",
    "e2e/",
    "playwright/",
    ".agents/",
    ".gemini/",
    ".cursor/",
    ".claude/",
    ".windsurf/",
    ".grok/",
    ".github/",
    "public/",
    "static/",
)

EXPECTED_TECHNICAL_DOCS: Tuple[Tuple[str, str, str], ...] = (
    ("component-hierarchy.md", "component-hierarchy", "technical/component-hierarchy.schema.json"),
    ("routing-and-rendering.md", "routing-and-rendering", "technical/routing-and-rendering.schema.json"),
    ("data-fetching-and-state.md", "data-fetching-and-state", "technical/data-fetching-and-state.schema.json"),
    ("tech-stack.md", "tech-stack", "technical/tech-stack.schema.json"),
    ("deployment-strategy.md", "deployment-strategy", "technical/deployment-strategy.schema.json"),
)

VALID_MERMAID_TYPES = (
    "flowchart",
    "sequenceDiagram",
    "classDiagram",
    "erDiagram",
    "stateDiagram",
    "graph",
    "gantt",
    "pie",
    "journey",
)

VALID_HOOK_MODES = ("deny", "ask", "off")
_SEMVER_TARGET_RE = re.compile(r"^v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
_PENDING_REQ_BLOCK_RE = re.compile(
    r"(###\s*\[REQ-[^\]]+\].*?)(?=###\s*\[REQ-|\n##\s+Milestone|\Z)",
    re.DOTALL,
)


def _read_pre_tool_use_mode(
    project_root: Path, override_mode: Optional[str] = None
) -> str:
    """Lee hooks.pre_tool_use_mode desde .spec/config.yaml (por defecto 'deny')."""
    if override_mode is not None:
        norm = override_mode.strip().lower()
        if norm in VALID_HOOK_MODES:
            return norm

    cfg_path = project_root / ".spec" / "config.yaml"
    if not cfg_path.is_file():
        return "deny"

    try:
        raw = cfg_path.read_text(encoding="utf-8")
    except OSError:
        return "deny"

    block_match = re.search(
        r"(?m)^hooks:\s*\r?\n((?:[ \t]+[^\r\n]*\r?\n?)*)",
        raw,
    )
    if not block_match:
        return "deny"

    mode_match = re.search(
        r"(?m)^[ \t]+pre_tool_use_mode:\s*[\"']?([^\"'\r\n#]+)",
        block_match.group(1),
    )
    if not mode_match:
        return "deny"

    value = mode_match.group(1).strip().strip("\"'").lower()
    return value if value in VALID_HOOK_MODES else "deny"


def _extract_active_requirements(pending_file: Path) -> List[Dict[str, Any]]:
    """Extrae requerimientos REQ-UI-* activos de pending.md y docs/backlog/items/*.md."""
    return collect_active_requirements(pending_file.parent)


def _normalize_guard_target(project_root: Path, raw_path: str) -> Optional[str]:
    """Normaliza la ruta destino relativa a project_root en formato POSIX, o None si queda fuera."""
    cleaned = (raw_path or "").strip()
    if not cleaned:
        return None

    root_resolved = Path(project_root).resolve()
    candidate = Path(cleaned)
    try:
        if candidate.is_absolute():
            rel = candidate.resolve().relative_to(root_resolved)
            return rel.as_posix()
        norm_rel = cleaned.replace("\\", "/")
        while norm_rel.startswith("./"):
            norm_rel = norm_rel[2:]
        resolved = (root_resolved / norm_rel).resolve()
        rel = resolved.relative_to(root_resolved)
        return rel.as_posix()
    except (ValueError, OSError):
        return None


def evaluate_guard_path(
    project_root: Path,
    raw_path: str,
    hook_mode: Optional[str] = None,
) -> Dict[str, str]:
    """Evalua una ruta para hooks PreToolUse retornando JSON estricto camelCase."""
    root = Path(project_root).resolve()
    mode = _read_pre_tool_use_mode(root, override_mode=hook_mode)
    if mode == "off":
        return {"decision": "allow"}

    rel_posix = _normalize_guard_target(root, raw_path)
    if not rel_posix or not _is_source_code_path(rel_posix):
        return {"decision": "allow"}

    pending_file = root / "docs" / "backlog" / "pending.md"
    active_reqs = _extract_active_requirements(pending_file)
    if not active_reqs:
        return {
            "decision": mode,
            "reason": (
                f"Edicion bloqueada en '{rel_posix}': no existe ningun requerimiento REQ-UI-* "
                "activo en docs/backlog/pending.md. Registra primero un requerimiento: "
                "Fast-Track con `fspec req:new \"<descripcion>\" --domain <DOM> --impact PATCH "
                "--version vX.Y.Z` o flujo completo con `fspec req:new \"<descripcion>\" "
                "--domain <DOM> --impact MINOR --version vX.Y.Z "
                "--uf docs/functional/user-flows/UF-<DOM>-001-<slug>.md --with-change-spec`."
            ),
        }

    matching_reqs: List[Dict[str, Any]] = []
    active_ids: List[str] = []
    for req in active_reqs:
        req_id = str(req.get("id") or "REQ-UNKNOWN")
        active_ids.append(req_id)
        art_paths = {
            re.sub(r"^(?:\./)+", "", art["path"].replace("\\", "/"))
            for art in req.get("boundaries", {}).get("artifacts", [])
            if isinstance(art, dict) and art.get("path")
        }
        if rel_posix in art_paths:
            matching_reqs.append(req)

    if not matching_reqs:
        ids_label = ", ".join(active_ids)
        return {
            "decision": mode,
            "reason": (
                f"Edicion bloqueada en '{rel_posix}': ningun REQ-UI-* activo declara este archivo "
                f"en 'Fronteras y Artefactos' (activos: {ids_label}). "
                f"Agrega '{rel_posix}' a 'Fronteras y Artefactos' del REQ-UI-* correspondiente "
                "o crea uno nuevo con `fspec req:new \"<descripcion>\" --domain <DOM> "
                "--impact PATCH --version vX.Y.Z`."
            ),
        }

    for req in matching_reqs:
        target_ver = str(req.get("target_version") or "").strip()
        if target_ver and _SEMVER_TARGET_RE.match(target_ver):
            return {"decision": "allow"}

    match_ids = ", ".join(str(r.get("id") or "REQ-UNKNOWN") for r in matching_reqs)
    return {
        "decision": mode,
        "reason": (
            f"Edicion bloqueada en '{rel_posix}': los requerimientos coincidentes ({match_ids}) "
            "no tienen una 'Version Objetivo' SemVer valida en docs/backlog/pending.md. "
            "Asigna una version SemVer valida (ej. `v0.2.0` o `1.2.3-rc.1`) en "
            "'- **Versión Objetivo:** `vX.Y.Z`' antes de modificar codigo fuente."
        ),
    }


def _check_markdown_links(md_file: Path, errors: List[str]) -> None:
    content = md_file.read_text(encoding="utf-8")
    stripped = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
    for label, raw_target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", stripped):
        target = raw_target.strip().split()[0]
        if not target or target.startswith(
            ("http://", "https://", "mailto:", "#", "file:", "conversation:", "sidecar:")
        ):
            continue
        clean_rel = target.split("#")[0]
        if not clean_rel or "[" in clean_rel or "{{" in clean_rel:
            continue
        resolved = (md_file.parent / clean_rel).resolve()
        if not resolved.exists():
            errors.append(
                f"Enlace roto en '{md_file.name}': [{label}]({raw_target}) -> no existe '{clean_rel}'"
            )


def _is_source_code_path(rel_posix: str) -> bool:
    if rel_posix.startswith(NON_SOURCE_PREFIXES):
        return False
    p = Path(rel_posix)
    if len(p.parts) == 1:
        return False
    return p.suffix.lower() in FRONTEND_SOURCE_EXTENSIONS


def _verify_staged_commits(
    project_root: Path,
    declared_artifacts: Set[str],
    has_active_reqs: bool,
    errors: List[str],
) -> None:
    try:
        res = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
    except Exception:
        return

    if res.returncode != 0:
        return

    staged_files = [
        line.strip().replace("\\", "/") for line in res.stdout.splitlines() if line.strip()
    ]
    if not staged_files:
        return

    staged_source = [f for f in staged_files if _is_source_code_path(f)]
    if not staged_source:
        return

    changelog_staged = "docs/backlog/changelog.md" in staged_files
    docs_staged = any(f.startswith("docs/") for f in staged_files)
    if changelog_staged:
        return

    if not has_active_reqs:
        errors.append(
            "Commit fantasma bloqueado: cambios en codigo frontend "
            f"({', '.join(staged_source[:5])}) sin ningun requerimiento activo en "
            "docs/backlog/pending.md ni cierre en changelog.md."
        )
        return

    undeclared = [f for f in staged_source if f not in declared_artifacts]
    if undeclared and not docs_staged:
        errors.append(
            "Violacion de fronteras (Commit fantasma parcial): los archivos en stage "
            f"({', '.join(undeclared[:5])}) no figuran en las 'Fronteras y Artefactos' de ningun "
            "REQ-UI-* activo en docs/backlog/pending.md."
        )


def _collect_declared_functional_refs(docs_dir: Path) -> Tuple[Set[str], Set[str]]:
    """Recolecta rutas posix e IDs UF-* declarados en pending.md y changelog.md."""
    declared_paths: Set[str] = set()
    declared_ids: Set[str] = set()
    backlog_dir = docs_dir / "backlog"

    files_to_scan: List[Path] = [backlog_dir / "pending.md", backlog_dir / "changelog.md"]
    items_dir = backlog_dir / "items"
    if items_dir.is_dir():
        files_to_scan.extend(sorted(items_dir.glob("*.md")))

    for fpath in files_to_scan:
        if not fpath.exists():
            continue
        raw = fpath.read_text(encoding="utf-8")
        stripped = re.sub(r"```.*?```", "", raw, flags=re.DOTALL)
        blocks = re.findall(
            r"(###\s*\[REQ-[^\]]+\].*?)(?=###\s*\[REQ-|\n##\s+(?:Milestone|Release)|\Z)",
            stripped,
            re.DOTALL,
        )
        for block in blocks:
            req_data = extract_requirement_data(block)
            func_ref = (req_data["references"]["functional"] or "").strip()
            if not func_ref or func_ref.upper().startswith("N/A"):
                continue
            norm_path = re.sub(r"^(?:\./)+", "", func_ref.replace("\\", "/"))
            declared_paths.add(norm_path)
            m_id = re.search(r"\b(UF-[A-Z0-9]+-\d+)\b", func_ref, re.IGNORECASE)
            if m_id:
                declared_ids.add(m_id.group(1).upper())

    return declared_paths, declared_ids


def _validate_functional_docs(
    docs_dir: Path,
    uf_schema: Dict,
    errors: List[str],
    warnings: List[str],
    strict_backlog: bool = False,
) -> None:
    func_dir = docs_dir / "functional"
    func_index = func_dir / "index.md"
    uf_dir = func_dir / "user-flows"

    if not func_index.exists():
        errors.append("Falta el archivo obligatorio docs/functional/index.md")
        return

    _check_markdown_links(func_index, errors)
    index_content = func_index.read_text(encoding="utf-8")

    uf_candidates: List[Path] = []
    if uf_dir.exists():
        for uf_file in sorted(uf_dir.glob("*.md")):
            if not uf_file.name.startswith("_"):
                uf_candidates.append(uf_file)
                if uf_file.name not in index_content:
                    warnings.append(
                        f"El flujo '{uf_file.name}' no esta catalogado en docs/functional/index.md (ejecuta 'frontend-spec sync')"
                    )

    for domain_dir in sorted(func_dir.iterdir()):
        if domain_dir.is_dir() and domain_dir.name != "user-flows":
            domain_index = domain_dir / "index.md"
            if not domain_index.exists():
                warnings.append(
                    f"Sub-dominio '{domain_dir.name}' sin sub-indice docs/functional/{domain_dir.name}/index.md"
                )
            else:
                _check_markdown_links(domain_index, errors)
                dom_content = domain_index.read_text(encoding="utf-8")
                for uf in sorted(domain_dir.rglob("*.md")):
                    if uf.name != "index.md" and not uf.name.startswith("_"):
                        uf_candidates.append(uf)
                        if uf.name not in dom_content:
                            warnings.append(
                                f"El flujo '{uf.name}' no figura en el sub-indice de {domain_dir.name}"
                            )

    declared_paths, declared_ids = _collect_declared_functional_refs(docs_dir)
    project_root = docs_dir.parent

    for uf_path in uf_candidates:
        _check_markdown_links(uf_path, errors)
        uf_data, has_fm = extract_user_flow_data(uf_path.read_text(encoding="utf-8"))
        if not has_fm:
            warnings.append(f"Flujo '{uf_path.name}': falta cabecera YAML Frontmatter")
        if uf_schema:
            errors.extend(validate_against_schema(uf_data, uf_schema, path=uf_path.name))

        uf_status = str(uf_data.get("status") or "").strip()
        if uf_status == "As-Is (Brownfield)":
            continue

        rel_posix = uf_path.relative_to(project_root).as_posix()
        uf_id = str(uf_data.get("id") or "").strip().upper()
        if not uf_id:
            m_stem = re.search(r"\b(UF-[A-Z0-9]+-\d+)\b", uf_path.stem, re.IGNORECASE)
            if m_stem:
                uf_id = m_stem.group(1).upper()

        is_covered = (rel_posix in declared_paths) or (bool(uf_id) and uf_id in declared_ids)
        if not is_covered:
            cov_msg = (
                f"Flujo '{rel_posix}' ({uf_id or uf_path.stem}) sin cobertura de REQ-UI-* "
                "en docs/backlog/pending.md ni docs/backlog/changelog.md"
            )
            if strict_backlog:
                errors.append(cov_msg)
            else:
                warnings.append(cov_msg)


def _validate_design_and_technical_docs(
    docs_dir: Path, errors: List[str], warnings: List[str]
) -> None:
    design_dir = docs_dir / "design"
    design_index = design_dir / "index.md"
    tokens_file = design_dir / "tokens-and-themes.md"
    tokens_schema = load_json_schema("design/tokens-and-themes.schema.json")

    if not design_index.exists():
        errors.append("Falta el archivo obligatorio docs/design/index.md")
    else:
        _check_markdown_links(design_index, errors)

    if not tokens_file.exists():
        errors.append("Falta el documento obligatorio docs/design/tokens-and-themes.md")
    else:
        _check_markdown_links(tokens_file, errors)
        tok_info = extract_design_tokens_summary(tokens_file.read_text(encoding="utf-8"))
        if not tok_info["has_fm"] or tok_info["artifact_type"] != "design-tokens":
            errors.append(
                "docs/design/tokens-and-themes.md debe declarar YAML Frontmatter con artifact_type: design-tokens"
            )
        if tokens_schema:
            props = tokens_schema.get("properties", {})
            if tok_info["theme_modes"] and "theme_modes" in props:
                errors.extend(
                    validate_against_schema(
                        tok_info["theme_modes"],
                        props["theme_modes"],
                        path="tokens-and-themes.md#theme_modes",
                    )
                )
            if tok_info["semantic_colors"] and "semantic_colors" in props:
                errors.extend(
                    validate_against_schema(
                        tok_info["semantic_colors"],
                        props["semantic_colors"],
                        path="tokens-and-themes.md#semantic_colors",
                    )
                )

    tech_dir = docs_dir / "technical"
    tech_index = tech_dir / "index.md"
    if not tech_index.exists():
        errors.append("Falta el archivo obligatorio docs/technical/index.md")
        return

    _check_markdown_links(tech_index, errors)
    tech_index_content = tech_index.read_text(encoding="utf-8")

    for filename, expected_art_type, schema_rel in EXPECTED_TECHNICAL_DOCS:
        tf_path = tech_dir / filename
        if not tf_path.exists():
            errors.append(f"Falta el documento tecnico obligatorio: docs/technical/{filename}")
            continue

        _check_markdown_links(tf_path, errors)
        fm, _, has_fm = parse_yaml_frontmatter(tf_path.read_text(encoding="utf-8"))
        if not has_fm or fm.get("artifact_type") != expected_art_type:
            warnings.append(
                f"Documento '{filename}': se recomienda frontmatter 'artifact_type: {expected_art_type}'"
            )

        schema = load_json_schema(schema_rel)
        if schema:
            props = schema.get("properties", {})
            for scalar_key in ("ecosystem", "default_rendering_mode", "mock_strategy", "hosting_model"):
                if scalar_key in fm and scalar_key in props and "{{" not in str(fm[scalar_key]):
                    errors.extend(
                        validate_against_schema(
                            fm[scalar_key], props[scalar_key], path=f"{filename}#{scalar_key}"
                        )
                    )

        if filename not in tech_index_content:
            warnings.append(f"El documento tecnico '{filename}' no figura en docs/technical/index.md")


def _validate_backlog(
    project_root: Path,
    docs_dir: Path,
    req_schema: Dict,
    errors: List[str],
    warnings: List[str],
    strict_backlog: bool = False,
) -> Tuple[Set[str], bool]:
    backlog_dir = docs_dir / "backlog"
    for name in ("index.md", "audit-proposals.md", "pending.md"):
        doc_p = backlog_dir / name
        if doc_p.exists():
            _check_markdown_links(doc_p, errors)

    items_dir = backlog_dir / "items"
    if items_dir.is_dir():
        for item_p in sorted(items_dir.glob("*.md")):
            if not item_p.name.startswith("_") and item_p.name != "index.md":
                _check_markdown_links(item_p, errors)

    pending_file = backlog_dir / "pending.md"
    declared_artifacts: Set[str] = set()
    has_active_reqs = False

    if not pending_file.exists():
        errors.append("Falta el archivo obligatorio docs/backlog/pending.md")
        return declared_artifacts, has_active_reqs

    active_reqs = collect_active_requirements(backlog_dir)
    print(f"[INFO] Requerimientos activos analizados en backlog: {len(active_reqs)}")
    has_active_reqs = len(active_reqs) > 0

    pending_raw = pending_file.read_text(encoding="utf-8")
    sync_match = re.search(
        r"<!--\s*SYNC:ITEMS:START\s*-->(.*?)<!--\s*SYNC:ITEMS:END\s*-->",
        pending_raw,
        re.DOTALL,
    )
    has_per_file = any(r.get("_source") == "per-file" for r in active_reqs)
    if sync_match:
        expected_items = render_pending_items_block(active_reqs).strip()
        actual_items = sync_match.group(1).strip()
        if actual_items != expected_items:
            drift_msg = (
                "Desincronizacion en docs/backlog/pending.md (<!-- SYNC:ITEMS:START/END -->): "
                "el bloque consolidado no coincide con los requerimientos activos (ejecuta 'frontend-spec sync')."
            )
            if strict_backlog:
                errors.append(drift_msg)
            else:
                warnings.append(drift_msg)
    elif has_per_file:
        drift_msg = (
            "docs/backlog/pending.md no contiene marcadores <!-- SYNC:ITEMS:START/END --> "
            "para enlazar los archivos de docs/backlog/items/ (ejecuta 'frontend-spec sync')."
        )
        if strict_backlog:
            errors.append(drift_msg)
        else:
            warnings.append(drift_msg)

    for req_data in active_reqs:
        req_id = req_data["id"] or "REQ-UNKNOWN"

        if req_schema:
            errors.extend(validate_against_schema(req_data, req_schema, path=req_id))

        if not req_data["boundaries"]["artifacts"]:
            errors.append(
                f"{req_id}: debe declarar al menos un archivo en 'Fronteras y Artefactos'"
            )
        if not req_data["acceptance_criteria"]:
            errors.append(
                f"{req_id}: debe incluir al menos una casilla '- [ ]' en 'Criterios de Aceptacion'"
            )

        func_ref = req_data["references"]["functional"]
        is_patch = req_data["impact_type"] == "PATCH"
        if not func_ref:
            if not is_patch:
                errors.append(
                    f"{req_id}: todo requerimiento {req_data['impact_type']} debe declarar 'Referencia Funcional' (UF-*.md)"
                )
        elif func_ref.upper().startswith("N/A"):
            if not is_patch:
                errors.append(
                    f"{req_id}: solo requerimientos PATCH (Fast-Track) pueden omitir Referencia Funcional ('N/A')"
                )
        elif not (project_root / func_ref).exists():
            errors.append(
                f"{req_id}: la Referencia Funcional '{func_ref}' no existe en disco"
            )

        for t_ref in req_data["references"]["technical"]:
            if not t_ref.upper().startswith("N/A") and not (project_root / t_ref).exists():
                errors.append(
                    f"{req_id}: la Referencia Tecnica '{t_ref}' no existe en disco"
                )

        change_spec_ref = req_data["references"].get("change_spec", "")
        if not is_patch and not change_spec_ref:
            errors.append(
                f"{req_id}: todo requerimiento {req_data['impact_type'] or 'MAJOR/MINOR'} debe declarar "
                "'- **Detalle de Cambio:**' (usa '--with-change-spec' en 'req:new')"
            )
        elif change_spec_ref:
            change_spec_path = project_root / change_spec_ref
            if not change_spec_path.is_file():
                errors.append(
                    f"{req_id}: el Detalle de Cambio '{change_spec_ref}' no existe en disco"
                )
            else:
                _check_markdown_links(change_spec_path, errors)

        for art in req_data["boundaries"]["artifacts"]:
            norm_path = art["path"].replace("\\", "/").lstrip("./")
            declared_artifacts.add(norm_path)
            if art["action"] in ("MODIFY", "DELETE") and not (project_root / norm_path).exists():
                errors.append(
                    f"{req_id}: archivo '{norm_path}' marcado como [{art['action']}] no existe en disco"
                )

    return declared_artifacts, has_active_reqs


def _validate_spec_json_sidecars(
    project_root: Path, errors: List[str]
) -> None:
    specs_dir = project_root / ".spec" / "specs"
    if not specs_dir.is_dir():
        return
    schema_mapping = {
        "tokens-and-themes.json": "design/tokens-and-themes.schema.json",
        "component-hierarchy.json": "technical/component-hierarchy.schema.json",
        "routing-and-rendering.json": "technical/routing-and-rendering.schema.json",
        "data-fetching-and-state.json": "technical/data-fetching-and-state.schema.json",
        "tech-stack.json": "technical/tech-stack.schema.json",
        "deployment-strategy.json": "technical/deployment-strategy.schema.json",
    }
    for json_file in sorted(specs_dir.glob("*.json")):
        if json_file.name.endswith(".tokens.json"):
            try:
                payload = json.loads(json_file.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f".spec/specs/{json_file.name}: JSON invalido ({exc})")
                continue
            errors.extend(
                validate_w3c_tokens_dict(payload, label=f".spec/specs/{json_file.name}")
            )
            continue

        if json_file.name.startswith("user-flow"):
            schema_rel = "user-flow.schema.json"
        else:
            schema_rel = schema_mapping.get(json_file.name)
        if not schema_rel:
            errors.append(
                f".spec/specs/{json_file.name}: nombre de especificacion JSON no reconocido"
            )
            continue
        schema = load_json_schema(schema_rel)
        if not schema:
            continue
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f".spec/specs/{json_file.name}: JSON invalido ({exc})")
            continue
        errors.extend(validate_against_schema(payload, schema, path=json_file.name))


def audit_github_dependabot_alerts(
    project_root: Path,
) -> Tuple[List[str], List[str], List[str]]:
    """Consulta alertas abiertas de Dependabot usando GitHub CLI (gh)."""
    sec_errors: List[str] = []
    sec_warnings: List[str] = []
    sec_infos: List[str] = []

    gh_bin = shutil.which("gh")
    if not gh_bin:
        sec_warnings.append(
            "GitHub CLI (gh) no detectado en PATH. Instala el prerrequisito 'gh' "
            "(ej. 'winget install --id GitHub.cli' o https://cli.github.com/) y ejecuta "
            "'gh auth login' para consultar alertas de Dependabot."
        )
        return sec_errors, sec_warnings, sec_infos

    try:
        proc = subprocess.run(
            [
                gh_bin,
                "api",
                "repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=100",
            ],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        sec_warnings.append(
            f"No se pudo ejecutar GitHub CLI (gh) para consultar Dependabot: {exc}."
        )
        return sec_errors, sec_warnings, sec_infos

    if proc.returncode != 0:
        raw_err = (proc.stderr or proc.stdout or "").strip()
        detail = raw_err.splitlines()[0] if raw_err else f"exit code {proc.returncode}"
        sec_warnings.append(
            f"No se pudo consultar Dependabot via GitHub CLI (gh): {detail}. "
            "Verifica 'gh auth status' (scope 'security_events') y que el repositorio "
            "tenga un remoto en GitHub."
        )
        return sec_errors, sec_warnings, sec_infos

    try:
        alerts = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        sec_warnings.append(
            f"Respuesta JSON invalida al consultar Dependabot via gh: {exc}."
        )
        return sec_errors, sec_warnings, sec_infos

    if not isinstance(alerts, list):
        sec_warnings.append(
            "Formato inesperado en respuesta de alertas de Dependabot via gh."
        )
        return sec_errors, sec_warnings, sec_infos

    if len(alerts) == 0:
        sec_infos.append("[OK] Dependabot (gh): 0 alertas de seguridad abiertas en GitHub.")
        return sec_errors, sec_warnings, sec_infos

    for alert in alerts:
        if not isinstance(alert, dict):
            continue
        num = alert.get("number", "?")
        advisory = alert.get("security_advisory") or {}
        vuln = alert.get("security_vulnerability") or {}
        dep = alert.get("dependency") or {}
        pkg = ((dep.get("package") or {}).get("name")) or "paquete-desconocido"
        sev = str(advisory.get("severity") or vuln.get("severity") or "unknown").lower()
        ghsa = advisory.get("ghsa_id") or advisory.get("cve_id") or "GHSA-N/A"
        patched = ((vuln.get("first_patched_version") or {}).get("identifier")) or "sin parche directo"
        msg = (
            f"Dependabot #{num} [{sev.upper()}] paquete '{pkg}' ({ghsa}) -> "
            f"actualizar a: {patched} (registra REQ-UI-SEC-*)"
        )
        if sev in ("critical", "high"):
            sec_errors.append(msg)
        else:
            sec_warnings.append(msg)

    return sec_errors, sec_warnings, sec_infos


def run_check(
    project_root: Path,
    check_staged: bool = False,
    strict_tokens: bool = False,
    check_security: bool = False,
    strict_backlog: bool = False,
) -> bool:
    """Ejecuta auditoria integral de especificaciones, esquemas, enlaces y commits staged."""
    project_root = Path(project_root).resolve()
    docs_dir = project_root / "docs"
    print(f"\n[INFO] Ejecutando verificacion de integridad frontend-spec en: {docs_dir}")

    errors: List[str] = []
    warnings: List[str] = []

    if not docs_dir.exists():
        print("[ERROR] Directorio docs/ no encontrado. Ejecuta 'frontend-spec init'.")
        return False

    uf_schema = load_json_schema("user-flow.schema.json") or {}
    req_schema = load_json_schema("requirement.schema.json") or {}

    _validate_functional_docs(docs_dir, uf_schema, errors, warnings, strict_backlog=strict_backlog)
    _validate_design_and_technical_docs(docs_dir, errors, warnings)
    declared_artifacts, has_active_reqs = _validate_backlog(
        project_root, docs_dir, req_schema, errors, warnings, strict_backlog=strict_backlog
    )
    _validate_spec_json_sidecars(project_root, errors)

    for md_file in sorted(docs_dir.rglob("*.md")):
        md_text = md_file.read_text(encoding="utf-8")
        for block in re.findall(r"```mermaid\s*\r?\n(.*?)\r?\n```", md_text, re.DOTALL):
            first_line = block.strip().splitlines()[0].strip() if block.strip() else ""
            if not any(first_line.startswith(vt) for vt in VALID_MERMAID_TYPES):
                warnings.append(
                    f"Diagrama Mermaid sin encabezado estandar en {md_file.name}: '{first_line}'"
                )

        rev_rows = count_rolling_history_rows(md_text)
        if rev_rows > 3:
            warnings.append(
                f"Historial de Revisiones en '{md_file.relative_to(docs_dir).as_posix()}' tiene {rev_rows} filas (maximo Rolling Window: 3)"
            )

    if check_staged:
        _verify_staged_commits(project_root, declared_artifacts, has_active_reqs, errors)

    if strict_tokens:
        errors.extend(scan_burned_hex_tokens(project_root))

    if check_security:
        sec_errors, sec_warnings, sec_infos = audit_github_dependabot_alerts(project_root)
        for info_msg in sec_infos:
            print(info_msg)
        warnings.extend(sec_warnings)
        errors.extend(sec_errors)

    print("-" * 60)
    if warnings:
        print(f"[WARN] Advertencias encontradas ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
    else:
        print("[OK] Cero advertencias de catalogo, Mermaid o Rolling Window.")

    if errors:
        print(f"\n[ERROR] Errores de integridad detectados ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
        return False

    print("[OK] Todos los artefactos, enlaces y esquemas superaron la verificacion.")
    return True
