import datetime
import re
from pathlib import Path
from typing import Dict, Optional

from frontend_spec.commands.sync_index_cmd import run_sync_index
from frontend_spec.common import read_config_settings, slugify
from frontend_spec.detector.ecosystem_detector import build_profile_context
from frontend_spec.validator.schema_validator import locate_framework_asset


def _find_audit_proposal(project_root: Path, audit_id: str) -> Optional[Dict[str, str]]:
    audit_file = project_root / "docs" / "backlog" / "audit-proposals.md"
    if not audit_file.exists():
        return None
    content = audit_file.read_text(encoding="utf-8")
    clean_id = audit_id.strip("[]")
    pattern = rf"###\s*\[{re.escape(clean_id)}\]\s*([^\n\r]+)(.*?)(?=###\s*\[|\Z)"
    match = re.search(pattern, content, re.DOTALL)
    if not match:
        return None

    title = match.group(1).strip()
    body = match.group(2)

    m_dom = re.search(r"-\s*\*\*Dominio:\*\*\s*`?([a-zA-Z0-9_-]+)`?", body)
    m_imp = re.search(
        r"-\s*\*\*Impacto Estimado:\*\*\s*`?(MAJOR|MINOR|PATCH)`?", body, re.IGNORECASE
    )
    m_sev = re.search(r"-\s*\*\*Severidad Sugerida:\*\*\s*`?(P[123])`?", body, re.IGNORECASE)
    m_evid = re.search(r"-\s*\*\*Evidencia en Código:\*\*\s*`?([^`\n\r]+)`?", body)

    return {
        "id": clean_id,
        "title": title,
        "domain": m_dom.group(1).strip() if m_dom else "core",
        "impact": m_imp.group(1).strip().upper() if m_imp else "PATCH",
        "priority": m_sev.group(1).strip().upper() if m_sev else "P2",
        "evidence": m_evid.group(1).strip() if m_evid else "",
    }


def _mark_audit_promoted(project_root: Path, audit_id: str, req_id: str) -> bool:
    audit_file = project_root / "docs" / "backlog" / "audit-proposals.md"
    if not audit_file.exists():
        return False
    content = audit_file.read_text(encoding="utf-8")
    clean_id = audit_id.strip("[]")
    pattern = rf"(###\s*\[{re.escape(clean_id)}\][^\n\r]*\n.*?-\s*\*\*Estado:\*\*\s*)([^\n\r]+)"
    updated, count = re.subn(
        pattern, rf"\1Promovido a {req_id}", content, count=1, flags=re.DOTALL
    )
    if count > 0:
        audit_file.write_text(updated, encoding="utf-8")
        return True
    return False


def _resolve_component_artifact(
    src_dir: str, ecosystem: str, domain: str, slug: str, slug_pascal: str
) -> str:
    dom = domain.lower()
    if ecosystem == "angular":
        return f"{src_dir}/app/{dom}/{slug}/{slug}.component.ts"
    if ecosystem in ("vue-vite", "nuxt"):
        return f"{src_dir}/features/{dom}/{slug_pascal}.vue"
    if ecosystem == "sveltekit":
        return f"{src_dir}/lib/components/{dom}/{slug_pascal}.svelte"
    if ecosystem == "astro":
        return f"{src_dir}/components/{dom}/{slug_pascal}.astro"
    if ecosystem in ("remix", "solid"):
        return f"{src_dir}/components/{dom}/{slug_pascal}.tsx"
    if ecosystem == "qwik":
        return f"{src_dir}/components/{dom}/{slug_pascal}/{slug_pascal}.tsx"
    return f"{src_dir}/features/{dom}/{slug_pascal}.tsx"


def _insert_req_under_milestone(pending_content: str, req_block: str, target_version: str) -> str:
    """Inserta req_block bajo '## Milestone <ver_header>' o crea la seccion al final."""
    clean_ver = target_version.strip()
    ver_header = clean_ver if clean_ver.startswith("v") else f"v{clean_ver}"
    heading_re = re.compile(
        rf"^##[ \t]+Milestone[ \t]+{re.escape(ver_header)}[ \t]*$", re.MULTILINE
    )
    match = heading_re.search(pending_content)

    if match:
        next_ms = re.search(
            r"\n(?:---\s*\n+)?##\s+Milestone\s+", pending_content[match.end() :]
        )
        sec_end = match.end() + next_ms.start() if next_ms else len(pending_content)
        sec_body = pending_content[match.end() : sec_end]
        sec_body = re.sub(
            r"\*\(Sin requerimientos pendientes[^\n]*?\)\.?\*", "", sec_body
        ).strip()
        if sec_body:
            new_sec = f"\n\n{sec_body}\n\n{req_block.strip()}\n"
        else:
            new_sec = f"\n\n{req_block.strip()}\n"
        return pending_content[: match.end()] + new_sec + pending_content[sec_end:]

    base = pending_content.rstrip()
    return f"{base}\n\n---\n\n## Milestone {ver_header}\n\n{req_block.strip()}\n"


def _create_change_spec_file(
    project_root: Path, req_id: str, title: str, impact: str
) -> str:
    """Crea docs/backlog/changes/<REQ-ID>.md desde el blueprint sin sobrescribir si ya existe."""
    rel_path = f"docs/backlog/changes/{req_id}.md"
    dest_path = project_root / "docs" / "backlog" / "changes" / f"{req_id}.md"
    if dest_path.exists():
        print(f"[INFO] Detalle de cambio existente conservado: {rel_path}")
        return rel_path

    template_path = project_root / ".spec" / "templates" / "_template_change_spec.md"
    if not template_path.exists():
        templates_root = locate_framework_asset("templates")
        if templates_root:
            cand = templates_root / ".spec" / "templates" / "_template_change_spec.md"
            if cand.exists():
                template_path = cand

    today = datetime.date.today().isoformat()
    if template_path.exists():
        raw = template_path.read_text(encoding="utf-8")
        rendered = (
            raw.replace("CHG-REQ-UI-[DOMINIO]-[NUM]", f"CHG-{req_id}")
            .replace("REQ-UI-[DOMINIO]-[NUM]", req_id)
            .replace("[Título del Cambio]", title)
            .replace("YYYY-MM-DD", today)
            .replace('impact_type: "MINOR"', f'impact_type: "{impact.upper()}"')
        )
    else:
        rendered = (
            f"---\n"
            f"id: CHG-{req_id}\n"
            f"requirement: {req_id}\n"
            f'impact_type: "{impact.upper()}"\n'
            f'status: "Borrador"\n'
            f"date: {today}\n"
            f"---\n\n"
            f"# CHG-{req_id}: {title}\n\n"
            f"## 1. Contexto y Objetivo / Diagnostico (/diagnose)\n"
            f"- **Problema o Necesidad UI:** Pendiente de detallar.\n\n"
            f"## 2. Impacto en Documentos Vivos (Delta)\n\n"
            f"| Documento Vivo | Tipo (`UF` / `Design` / `Technical`) | Accion (`Enriquecer` / `Crear` / `Sin impacto`) | Detalle del Delta |\n"
            f"| :--- | :--- | :--- | :--- |\n\n"
            f"## 3. Diseno Tactico y Plan Paso a Paso\n\n"
            f"## 4. Plan de Pruebas y Riesgos\n"
        )

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_text(rendered, encoding="utf-8")
    print(f"[OK] Detalle de cambio creado: {rel_path}")
    return rel_path


def run_new_req(
    project_root: Path,
    title: Optional[str] = None,
    domain: str = "core",
    priority: str = "P2",
    impact: str = "MINOR",
    target_version: Optional[str] = None,
    uf_ref: Optional[str] = None,
    tokens: Optional[str] = None,
    fast_track: bool = False,
    from_audit: Optional[str] = None,
    with_change_spec: bool = False,
    per_file: Optional[bool] = None,
) -> Optional[str]:
    """Registra un requerimiento REQ-UI-* en pending.md o items/<REQ-ID>.md y sincroniza indices."""
    project_root = Path(project_root).resolve()
    pending_file = project_root / "docs" / "backlog" / "pending.md"
    changelog_file = project_root / "docs" / "backlog" / "changelog.md"

    if not pending_file.exists():
        print("[ERROR] docs/backlog/pending.md no encontrado. Ejecuta 'frontend-spec init' primero.")
        return None

    audit_info: Optional[Dict[str, str]] = None
    if from_audit:
        audit_info = _find_audit_proposal(project_root, from_audit)
        if not audit_info:
            print(f"[ERROR] Propuesta '{from_audit}' no encontrada en docs/backlog/audit-proposals.md.")
            return None
        title = title or audit_info["title"]
        domain = audit_info["domain"]
        impact = audit_info["impact"]
        priority = priority if priority != "P2" else audit_info["priority"]
        print(f"[INFO] Promoviendo [{audit_info['id']}]: '{title}' ({impact}, {priority})")
    elif not title:
        print("[ERROR] Debes indicar un titulo o usar --from-audit <ID>.")
        return None

    pending_content = pending_file.read_text(encoding="utf-8")
    changelog_content = changelog_file.read_text(encoding="utf-8") if changelog_file.exists() else ""
    items_dir = project_root / "docs" / "backlog" / "items"
    items_content = ""
    if items_dir.is_dir():
        items_content = "\n".join(
            p.read_text(encoding="utf-8") for p in sorted(items_dir.glob("*.md"))
        )

    domain_upper = re.sub(r"[^A-Z0-9]", "", domain.upper()) or "CORE"
    combined = pending_content + "\n" + changelog_content + "\n" + items_content
    existing_ids = re.findall(rf"REQ-(?:UI-)?{domain_upper}-(\d+)", combined)
    next_num = max(int(i) for i in existing_ids) + 1 if existing_ids else 1
    req_id = f"REQ-UI-{domain_upper}-{next_num:03d}"

    cfg = read_config_settings(project_root)
    profile = build_profile_context(project_root, ecosystem_key=cfg["ecosystem"])

    if not target_version:
        stripped_for_ms = re.sub(
            r"<!--\s*SYNC:ITEMS:START\s*-->.*?<!--\s*SYNC:ITEMS:END\s*-->",
            "",
            pending_content,
            flags=re.DOTALL,
        )
        v_match = re.search(r"##\s+Milestone\s+([^\s\n]+)", stripped_for_ms)
        target_version = v_match.group(1).strip() if v_match else cfg["current_milestone"]

    is_fast_track = fast_track or (impact.upper() == "PATCH")
    slug = slugify(title)
    slug_snake = slug.replace("-", "_")
    slug_pascal = "".join(p.capitalize() for p in slug.split("-"))

    src_artifact = _resolve_component_artifact(
        cfg["src_dir"], profile["ecosystem"], domain, slug, slug_pascal
    )
    test_artifact = (
        cfg["test_pattern"]
        .replace("{slug}", slug)
        .replace("{slug_snake}", slug_snake)
        .replace("{slug_pascal}", slug_pascal)
        .replace("{domain}", domain.lower())
    )

    if audit_info and audit_info.get("evidence"):
        clean_evid = audit_info["evidence"].split(":")[0].strip()
        if (project_root / clean_evid).exists():
            src_artifact = clean_evid

    action_src = "MODIFY" if (project_root / src_artifact).exists() else "NEW"
    token_line = tokens or "color-surface, color-primary, color-text-main"
    token_spans = ", ".join(
        f"`{t.strip('` ')}`" for t in token_line.split(",") if t.strip("` ")
    )
    clean_uf_ref = uf_ref.strip() if uf_ref else ""
    change_spec_line = ""
    if with_change_spec:
        change_spec_rel = _create_change_spec_file(project_root, req_id, title, impact.upper())
        change_spec_line = f"\n- **Detalle de Cambio:** `{change_spec_rel}`"

    if is_fast_track:
        resolved_uf = clean_uf_ref or "N/A (PATCH / Fast-Track)"
        req_block = f"""
### [{req_id}] {title}
- **Prioridad:** {priority}
- **Tipo:** Hotfix / Fix (PATCH - Fast-Track)
- **Versión Objetivo:** `{target_version}`
- **Referencia Funcional:** `{resolved_uf}`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`, `docs/technical/component-hierarchy.md`{change_spec_line}
- **Tokens Consumidos:** {token_spans}

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `{src_artifact}` [{action_src}]
  - `{test_artifact}` [NEW]
- **Restricciones:**
  - Carril Fast-Track (`PATCH`): prohibido romper rutas, props publicas, contratos RFC 7807 o quemar valores CSS fuera de tokens.

#### Criterios de Aceptación:
- [ ] Reproducir el defecto con `/diagnose` mediante test automatizado de regresion en rojo antes del fix.
- [ ] Aplicar correccion minima verificando tests unitarios + `axe-core` al 100%.
"""
    else:
        resolved_uf = clean_uf_ref or f"docs/functional/user-flows/UF-{domain_upper}-{next_num:03d}-{slug}.md"
        req_block = f"""
### [{req_id}] {title}
- **Prioridad:** {priority}
- **Tipo:** Feature ({impact.upper()})
- **Versión Objetivo:** `{target_version}`
- **Referencia Funcional:** `{resolved_uf}`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`, `docs/technical/component-hierarchy.md`, `docs/technical/routing-and-rendering.md`{change_spec_line}
- **Tokens Consumidos:** {token_spans}

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `{src_artifact}` [{action_src}]
  - `{test_artifact}` [NEW]
- **Restricciones:**
  - Cumplir directivas Anti-AI Slop, simetria claro/oscuro, FSM e invariantes verificables y cero secretos en cliente.

#### Criterios de Aceptación:
- [ ] Implementar flujo UX y estados borde (`Loading`, `Empty`, `Error` RFC 7807) consumiendo solo semantic design tokens.
- [ ] Pruebas unitarias (`axe-core`) y E2E Playwright en viewports pasando al 100%.
"""

    use_per_file = (
        per_file
        if per_file is not None
        else (cfg.get("backlog_mode") == "multi-file")
    )

    if use_per_file:
        items_dir.mkdir(parents=True, exist_ok=True)
        item_file = items_dir / f"{req_id}.md"
        item_file.write_text(req_block.strip() + "\n", encoding="utf-8")
        dest_label = f"docs/backlog/items/{req_id}.md"
    else:
        updated_pending = _insert_req_under_milestone(pending_content, req_block, target_version)
        pending_file.write_text(updated_pending, encoding="utf-8")
        dest_label = "docs/backlog/pending.md"

    if from_audit and _mark_audit_promoted(project_root, from_audit, req_id):
        print(f"[OK] Estado actualizado en audit-proposals.md: Promovido a {req_id}")

    run_sync_index(project_root)
    print(f"[OK] Requerimiento creado: {req_id} en {dest_label}")
    if not is_fast_track:
        print(f"[INFO] Crea/actualiza '{resolved_uf}' antes de ejecutar 'frontend-spec check'.")
    elif clean_uf_ref:
        print(f"[INFO] Enriquece '{resolved_uf}' si el fix revela estados borde o accesibilidad faltante.")
    return req_id
