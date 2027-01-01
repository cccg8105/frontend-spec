import datetime
import re
import subprocess
from pathlib import Path
from typing import Optional

from frontend_spec.commands.sync_index_cmd import collect_active_requirements, run_sync_index
from frontend_spec.common import read_config_settings
from frontend_spec.detector.version_extractor import (
    compare_versions,
    compute_next_milestone,
    extract_version,
    update_version,
)


def run_resolve(
    project_root: Path,
    req_id: str,
    auto_bump: bool = False,
    force_version: bool = False,
) -> bool:
    """Archiva un REQ-UI-* completado en changelog.md, sincroniza indices y opcionalmente hace bump."""
    project_root = Path(project_root).resolve()
    docs_dir = project_root / "docs"
    pending_file = docs_dir / "backlog" / "pending.md"
    changelog_file = docs_dir / "backlog" / "changelog.md"

    if not pending_file.exists() or not changelog_file.exists():
        print("[ERROR] docs/backlog/pending.md o changelog.md no encontrados.")
        return False

    pending_content = pending_file.read_text(encoding="utf-8")
    stripped_pending = re.sub(
        r"<!--\s*SYNC:ITEMS:START\s*-->.*?<!--\s*SYNC:ITEMS:END\s*-->",
        "",
        pending_content,
        flags=re.DOTALL,
    )
    pattern = rf"(###\s*\[{re.escape(req_id)}\].*?)(?=###\s*\[REQ-|\n##\s+Milestone|\Z)"
    match = re.search(pattern, pending_content, re.DOTALL)
    # Asegurar que no coincidió dentro de SYNC:ITEMS
    sync_m = re.search(
        r"<!--\s*SYNC:ITEMS:START\s*-->.*?<!--\s*SYNC:ITEMS:END\s*-->",
        pending_content,
        re.DOTALL,
    )
    if match and sync_m and sync_m.start() <= match.start() < sync_m.end():
        match = re.search(pattern, stripped_pending, re.DOTALL)

    item_file_found: Optional[Path] = None
    item_content = ""
    if match and not (sync_m and sync_m.start() <= match.start() < sync_m.end()):
        req_block = re.sub(r"(?:\r?\n---\s*)+\Z", "", match.group(1).strip()).strip()
        new_pending = pending_content[: match.start()] + pending_content[match.end() :]
        new_pending = re.sub(r"\n{3,}", "\n\n", new_pending).rstrip() + "\n"
        pending_file.write_text(new_pending, encoding="utf-8")
        print(f"[OK] Requerimiento {req_id} retirado de docs/backlog/pending.md")
    else:
        items_dir = docs_dir / "backlog" / "items"
        if items_dir.is_dir():
            cand = items_dir / f"{req_id}.md"
            candidates = [cand] if cand.is_file() else sorted(items_dir.glob("*.md"))
            for fpath in candidates:
                if fpath.name.startswith("_") or fpath.name == "index.md":
                    continue
                txt = fpath.read_text(encoding="utf-8")
                m_item = re.search(pattern, txt, re.DOTALL)
                if m_item:
                    item_file_found = fpath
                    item_content = txt
                    match = m_item
                    break
        if not item_file_found or not match:
            print(
                f"[ERROR] Requerimiento {req_id} no encontrado en docs/backlog/pending.md ni en docs/backlog/items/."
            )
            return False
        req_block = re.sub(r"(?:\r?\n---\s*)+\Z", "", match.group(1).strip()).strip()
        remaining = (item_content[: match.start()] + item_content[match.end() :]).strip()
        if not remaining:
            item_file_found.unlink()
        else:
            item_file_found.write_text(remaining + "\n", encoding="utf-8")
        print(f"[OK] Requerimiento {req_id} retirado de docs/backlog/items/{item_file_found.name}")

    v_match = re.search(r"-\s*\*\*Versión Objetivo:\*\*\s*`?([^\n`]+)`?", req_block)
    raw_ver = v_match.group(1).strip() if v_match else "v0.1.0"
    if raw_ver.upper() == "N/A":
        target_version = "N/A"
    elif raw_ver.startswith(("v", "V")):
        target_version = f"v{raw_ver[1:]}"
    else:
        target_version = f"v{raw_ver}"

    # 1. Sincronizar indices y bloque SYNC:ITEMS
    run_sync_index(project_root)

    # 2. Registrar en changelog.md
    changelog_content = changelog_file.read_text(encoding="utf-8")
    today = datetime.date.today().isoformat()
    resolved_block = re.sub(r"-\s*\[ \]", "- [x]", req_block)
    lines = resolved_block.splitlines()
    if lines:
        lines.insert(1, f"- **Fecha de Resolución:** `{today}`")
        resolved_block = "\n".join(lines)

    version_header_regex = rf"^##\s+Release\s+{re.escape(target_version)}\b[^\n]*"
    header_match = re.search(version_header_regex, changelog_content, re.MULTILINE)
    if header_match:
        end_pos = header_match.end()
        updated_changelog = (
            changelog_content[:end_pos]
            + f"\n\n{resolved_block}\n"
            + changelog_content[end_pos:]
        )
    else:
        updated_changelog = (
            changelog_content.rstrip()
            + f"\n\n---\n\n## Release {target_version} (Actualizado: {today})\n\n{resolved_block}\n"
        )
    changelog_file.write_text(updated_changelog, encoding="utf-8")
    print(f"[OK] Requerimiento {req_id} archivado en docs/backlog/changelog.md")

    # 3. Auto-bump opcional en package.json + .spec/config.yaml
    if auto_bump:
        cfg = read_config_settings(project_root)
        manifest_path = project_root / cfg["manifest_path"]
        manifest_fmt = cfg["manifest_format"]
        scheme = cfg["versioning_scheme"]
        clean_ver = target_version.lstrip("vV")

        current_manifest_ver = extract_version(manifest_path, manifest_fmt)
        if (
            current_manifest_ver
            and compare_versions(clean_ver, current_manifest_ver) < 0
            and not force_version
        ):
            print(
                f"[WARN] Proteccion anti-downgrade: {clean_ver} < {current_manifest_ver} en "
                f"{manifest_path.name}. Usa --force-version para sobrescribir."
            )
        else:
            if (manifest_path.exists() or manifest_fmt == "plain") and update_version(
                manifest_path, manifest_fmt, clean_ver
            ):
                print(f"[OK] Manifiesto {manifest_path.name} actualizado a {clean_ver}")

            config_file = project_root / ".spec" / "config.yaml"
            if config_file.exists():
                next_ms = compute_next_milestone(clean_ver, scheme)
                cfg_txt = config_file.read_text(encoding="utf-8")
                cfg_txt = re.sub(
                    r'^current_version:\s*["\']?[^"\'\r\n]+["\']?',
                    f'current_version: "{clean_ver}"',
                    cfg_txt,
                    flags=re.MULTILINE,
                )
                cfg_txt = re.sub(
                    r'^current_milestone:\s*["\']?[^"\'\r\n]+["\']?',
                    f'current_milestone: "{next_ms}"',
                    cfg_txt,
                    flags=re.MULTILINE,
                )
                config_file.write_text(cfg_txt, encoding="utf-8")

    # 4. Actualizar grafo Graphify si existe
    if (project_root / "graphify-out").exists():
        try:
            res = subprocess.run(
                ["graphify", "update"],
                cwd=str(project_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            if res.returncode == 0:
                print("[OK] Grafo Graphify actualizado (graphify update).")
        except Exception:
            pass

    func_ref_match = re.search(
        r"-\s*\*\*Referencia\s+Funcional:\*\*\s*([^\r\n]+)",
        req_block,
        re.IGNORECASE,
    )
    if func_ref_match:
        raw_func = func_ref_match.group(1).strip()
        if raw_func and not re.match(r"^`?N/A\b", raw_func, re.IGNORECASE):
            print(
                f"[INFO] Checklist Pre-Resolve (Documentos Vivos Funcionales a confirmar/enriquecer): {raw_func}"
            )

    tech_refs_match = re.search(
        r"-\s*\*\*Referencias?\s+T[eé]cnicas?:\*\*\s*([^\r\n]+)",
        req_block,
        re.IGNORECASE,
    )
    if tech_refs_match:
        raw_refs = tech_refs_match.group(1).strip()
        if raw_refs and not re.match(r"^`?N/A\b", raw_refs, re.IGNORECASE):
            print(f"[INFO] Checklist Pre-Resolve (Referencias Tecnicas a confirmar/actualizar): {raw_refs}")

    def _norm_ver(ver: str) -> str:
        v = (ver or "").strip().strip("` ")
        if not v or v.upper() == "N/A":
            return "N/A"
        return f"v{v[1:]}" if v.startswith(("v", "V")) else f"v{v}"

    active_reqs = collect_active_requirements(pending_file.parent)
    remaining_in_milestone = sum(
        1 for req in active_reqs if _norm_ver(req.get("target_version", "")) == target_version
    )
    if re.match(r"^v\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$", target_version):
        if auto_bump or remaining_in_milestone == 0:
            print(
                f"[RELEASE-HINT] Hito {target_version} listo para corte de release.\n"
                "Si ya integraste los cambios en 'main' y deseas publicar:\n"
                f'  1. git tag -a {target_version} -m "Release {target_version}"\n'
                "  2. git push origin main --follow-tags\n"
                f"  3. gh release create {target_version} --generate-notes"
            )
        elif remaining_in_milestone > 0:
            print(
                f"[INFO] Quedan {remaining_in_milestone} requerimiento(s) activo(s) en {target_version} antes del corte de release."
            )

    return True
