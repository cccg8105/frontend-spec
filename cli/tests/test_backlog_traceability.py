import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CLI_DIR.parent
CLI_MAIN = CLI_DIR / "main.py"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

from frontend_spec.commands.check_cmd import run_check
from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.new_req_cmd import _insert_req_under_milestone, run_new_req
from frontend_spec.commands.resolve_cmd import run_resolve
from frontend_spec.commands.sync_index_cmd import run_sync_index


def _write_valid_uf(
    uf_path: Path,
    uf_id: str,
    title: str,
    domain: str,
    status: str = "Activo",
) -> None:
    uf_path.parent.mkdir(parents=True, exist_ok=True)
    uf_path.write_text(
        f"""---
id: {uf_id}
title: "{title}"
domain: "{domain}"
actor: "Usuario Final"
route: "/{domain}"
status: "{status}"
auth_required: false
fsm_required: false
viewports:
  - mobile
  - desktop
---

# {uf_id}: {title}

## 2. Diagrama del Flujo de Interaccion (Mermaid)
```mermaid
flowchart TD
    A --> B
```

## 4. Matriz de Estados de Interfaz y Casos Borde

| Estado UI | Condicion de Disparo | Que ve el usuario | Accion / Recuperacion |
| :--- | :--- | :--- | :--- |
| **Loading** | Carga inicial | Skeleton | Esperar |

## 6. Accesibilidad (WCAG 2.1 AA) y Responsive
- **Foco Inicial y Teclado:** Foco inicial en titulo principal.
- **Roles Semánticos:** Uso de main y heading.
- **Responsive:** Sin desbordamiento horizontal en 390px.
""",
        encoding="utf-8",
    )


class TestBacklogTraceability(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_insert_req_under_milestone_grouping_and_placeholder_cleanup(self):
        base_pending = (
            "# Backlog\n\n---\n\n"
            "## Milestone v0.2.0\n\n"
            "*(Sin requerimientos pendientes. Ejecuta el protocolo para registrar el primero).*\n"
        )
        req_v020_a = "### [REQ-UI-CORE-001] App Shell\n- **Prioridad:** P1\n"
        res1 = _insert_req_under_milestone(base_pending, req_v020_a, "v0.2.0")
        self.assertNotIn("Sin requerimientos pendientes", res1)
        self.assertIn("## Milestone v0.2.0\n\n### [REQ-UI-CORE-001] App Shell", res1)

        # Nuevo milestone sin prefijo 'v' se normaliza a '## Milestone v0.3.0' al final
        req_v030 = "### [REQ-UI-AUTH-001] Login\n- **Prioridad:** P1\n"
        res2 = _insert_req_under_milestone(res1, req_v030, "0.3.0")
        self.assertIn("\n---\n\n## Milestone v0.3.0\n\n### [REQ-UI-AUTH-001] Login", res2)

        # Segundo REQ en v0.2.0 debe insertarse antes de '## Milestone v0.3.0'
        req_v020_b = "### [REQ-UI-CORE-002] Tokens\n- **Prioridad:** P2\n"
        res3 = _insert_req_under_milestone(res2, req_v020_b, "v0.2.0")
        pos_001 = res3.index("REQ-UI-CORE-001")
        pos_002 = res3.index("REQ-UI-CORE-002")
        pos_m03 = res3.index("## Milestone v0.3.0")
        pos_auth = res3.index("REQ-UI-AUTH-001")
        self.assertLess(pos_001, pos_002)
        self.assertLess(pos_002, pos_m03)
        self.assertLess(pos_m03, pos_auth)

    def test_sync_index_filters_fenced_blocks_adds_version_and_sorts_deterministically(self):
        proj = self.tmp / "sync-sort"
        run_init(proj, harness="antigravity")

        # Crear requerimientos en orden desordenado de version, prioridad e ID
        run_new_req(proj, title="Dashboard v0.10", domain="dash", priority="P1", impact="PATCH", target_version="v0.10.0")
        run_new_req(proj, title="Auth P2 v0.3", domain="auth", priority="P2", impact="PATCH", target_version="v0.3.0")
        run_new_req(proj, title="Core P2 v0.2", domain="core", priority="P2", impact="PATCH", target_version="v0.2.0")
        run_new_req(proj, title="Billing P1 v0.3", domain="billing", priority="P1", impact="PATCH", target_version="v0.3.0")
        run_new_req(proj, title="Auth P1 v0.3", domain="auth", priority="P1", impact="PATCH", target_version="v0.3.0")

        # Inyectar bloque cercado con falso REQ en pending.md
        pending_file = proj / "docs" / "backlog" / "pending.md"
        pending_file.write_text(
            pending_file.read_text(encoding="utf-8")
            + "\n```markdown\n### [REQ-UI-FAKE-999] Ejemplo cercado\n- **Prioridad:** P1\n- **Tipo:** Hotfix (PATCH)\n- **Versión Objetivo:** `v0.1.0`\n```\n",
            encoding="utf-8",
        )

        synced_reqs, synced_ufs = run_sync_index(proj)
        self.assertEqual(synced_reqs, 5)
        self.assertEqual(synced_ufs, 0)

        idx_text = (proj / "docs" / "backlog" / "index.md").read_text(encoding="utf-8")
        self.assertNotIn("REQ-UI-FAKE-999", idx_text)
        self.assertIn("| ID Requerimiento | Título | Version |", idx_text)

        # Verificar orden determinista: SemVer asc -> Prioridad (P1, P2, P3) -> req_id
        order = [
            "REQ-UI-CORE-001",     # v0.2.0, P2
            "REQ-UI-AUTH-002",     # v0.3.0, P1
            "REQ-UI-BILLING-001",  # v0.3.0, P1
            "REQ-UI-AUTH-001",     # v0.3.0, P2
            "REQ-UI-DASH-001",     # v0.10.0, P1
        ]
        positions = [idx_text.index(rid) for rid in order]
        self.assertEqual(positions, sorted(positions))

    def test_inverse_uf_coverage_strict_backlog_and_cli_parser(self):
        proj = self.tmp / "traceability"
        run_init(proj, harness="antigravity")

        uf_orphan = proj / "docs" / "functional" / "user-flows" / "UF-AUTH-001-login.md"
        _write_valid_uf(uf_orphan, "UF-AUTH-001", "Login accesible", "auth", status="Activo")

        uf_brownfield = proj / "docs" / "functional" / "user-flows" / "UF-LEGACY-001-old.md"
        _write_valid_uf(uf_brownfield, "UF-LEGACY-001", "Flujo legado", "legacy", status="As-Is (Brownfield)")

        run_sync_index(proj)

        # Sin --strict-backlog: emite warning pero retorna True
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ok_lenient = run_check(proj, strict_backlog=False)
        self.assertTrue(ok_lenient)
        self.assertIn("UF-AUTH-001", buf.getvalue())
        self.assertNotIn("UF-LEGACY-001", buf.getvalue())

        # Con --strict-backlog via CLI subprocess: retorna exit code 1 por UF huerfano
        proc_fail = subprocess.run(
            [sys.executable, str(CLI_MAIN), "check", "--strict-backlog", "--dir", str(proj)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc_fail.returncode, 1)
        self.assertIn("UF-AUTH-001", proc_fail.stdout)

        # Un bloque cercado en pending.md NO cuenta como cobertura real
        pending_file = proj / "docs" / "backlog" / "pending.md"
        orig_pending = pending_file.read_text(encoding="utf-8")
        pending_file.write_text(
            orig_pending
            + "\n```markdown\n### [REQ-UI-AUTH-999] Falso\n- **Referencia Funcional:** `docs/functional/user-flows/UF-AUTH-001-login.md`\n```\n",
            encoding="utf-8",
        )
        self.assertFalse(run_check(proj, strict_backlog=True))
        pending_file.write_text(orig_pending, encoding="utf-8")

        # Vincular UF-AUTH-001 con un REQ-UI-* en pending.md -> pasa --strict-backlog
        req_id = run_new_req(
            proj,
            title="Login accesible",
            domain="auth",
            priority="P1",
            impact="MINOR",
            target_version="v0.2.0",
            uf_ref="docs/functional/user-flows/UF-AUTH-001-login.md",
            with_change_spec=True,
        )
        self.assertEqual(req_id, "REQ-UI-AUTH-001")

        proc_ok = subprocess.run(
            [sys.executable, str(CLI_MAIN), "check", "--strict-backlog", "--dir", str(proj)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)

        # Al resolver y archivar en changelog.md, sigue pasando --strict-backlog
        self.assertTrue(run_resolve(proj, "REQ-UI-AUTH-001", auto_bump=False))
        self.assertTrue(run_check(proj, strict_backlog=True))

    def test_sample_dashboard_ui_passes_strict_backlog(self):
        pilot_dir = REPO_ROOT / "examples" / "sample-dashboard-ui"
        self.assertTrue(run_check(pilot_dir, strict_backlog=True))


if __name__ == "__main__":
    unittest.main()
