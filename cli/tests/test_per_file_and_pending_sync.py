import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parent.parent
CLI_MAIN = CLI_DIR / "main.py"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

from frontend_spec.commands.check_cmd import evaluate_guard_path, run_check
from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.new_req_cmd import run_new_req
from frontend_spec.commands.resolve_cmd import run_resolve
from frontend_spec.commands.sync_index_cmd import (
    collect_active_requirements,
    run_sync_index,
)


class TestPerFileAndPendingSync(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _init_project(self, name: str = "demo-app") -> Path:
        proj = self.tmp / name
        proj.mkdir()
        (proj / "package.json").write_text(
            json.dumps(
                {
                    "name": name,
                    "version": "1.0.0",
                    "dependencies": {"react": "19.0.0", "vite": "6.0.0"},
                }
            ),
            encoding="utf-8",
        )
        (proj / "tsconfig.json").write_text("{}", encoding="utf-8")
        run_init(proj, harness="antigravity", versioning="semver")
        return proj

    def test_per_file_cli_flag_and_sync_items_aggregation(self):
        proj = self._init_project("per-file-app")

        # Crear item PATCH en v1.2.0 usando CLI --per-file
        proc = subprocess.run(
            [
                sys.executable,
                str(CLI_MAIN),
                "req:new",
                "Ajustar contraste de badge",
                "--domain",
                "ui",
                "--impact",
                "PATCH",
                "--version",
                "v1.2.0",
                "--per-file",
                "--dir",
                str(proj),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        item_patch = proj / "docs" / "backlog" / "items" / "REQ-UI-UI-001.md"
        self.assertTrue(item_patch.is_file())

        # Crear item MAJOR en v1.2.0 usando alias --multi-file (con UF y Change Spec)
        uf_path = proj / "docs" / "functional" / "user-flows" / "UF-AUTH-001-sso.md"
        uf_path.write_text(
            """---
id: UF-AUTH-001
title: "SSO Login"
domain: "auth"
actor: "Usuario"
route: "/sso"
status: "Activo"
---

# UF-AUTH-001: SSO Login

## 2. Diagrama del Flujo de Interaccion (Mermaid)
```mermaid
flowchart TD
    A --> B
```

## 4. Matriz de Estados de Interfaz y Casos Borde

| Estado UI | Condicion de Disparo | Que ve el usuario | Accion / Recuperacion |
| :--- | :--- | :--- | :--- |
| **Loading** | Submit | Spinner | Esperar |

## 6. Accesibilidad (WCAG 2.1 AA) y Responsive
- **Foco Inicial y Teclado:** Foco en boton SSO.
- **Roles Semánticos:** main y button.
""",
            encoding="utf-8",
        )
        proc2 = subprocess.run(
            [
                sys.executable,
                str(CLI_MAIN),
                "req:new",
                "Integrar SSO corporativo",
                "--domain",
                "auth",
                "--priority",
                "P1",
                "--impact",
                "MAJOR",
                "--version",
                "v1.2.0",
                "--uf",
                "docs/functional/user-flows/UF-AUTH-001-sso.md",
                "--with-change-spec",
                "--multi-file",
                "--dir",
                str(proj),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc2.returncode, 0, proc2.stdout + proc2.stderr)
        item_major = proj / "docs" / "backlog" / "items" / "REQ-UI-AUTH-001.md"
        self.assertTrue(item_major.is_file())

        # Agregar item inline MINOR en v1.1.0 para verificar orden SemVer ascendente y mezcla inline + items/
        req_inline = run_new_req(
            proj,
            title="Fix rapido de padding",
            domain="core",
            impact="PATCH",
            target_version="v1.1.0",
            per_file=False,
        )
        self.assertEqual(req_inline, "REQ-UI-CORE-001")

        pending_txt = (proj / "docs" / "backlog" / "pending.md").read_text(encoding="utf-8")
        self.assertIn("<!-- SYNC:ITEMS:START -->", pending_txt)
        self.assertIn("<!-- SYNC:ITEMS:END -->", pending_txt)
        self.assertIn("## Milestone v1.1.0 (Impacto Máximo: `PATCH`)", pending_txt)
        self.assertIn("## Milestone v1.2.0 (Impacto Máximo: `MAJOR`)", pending_txt)
        self.assertLess(
            pending_txt.index("## Milestone v1.1.0"),
            pending_txt.index("## Milestone v1.2.0"),
        )
        self.assertIn("[REQ-UI-AUTH-001](./items/REQ-UI-AUTH-001.md)", pending_txt)
        self.assertIn("[REQ-UI-UI-001](./items/REQ-UI-UI-001.md)", pending_txt)
        self.assertIn("`REQ-UI-CORE-001` (inline en `pending.md`)", pending_txt)

        # Hook PreToolUse debe reconocer artefacto declarado dentro de items/*.md
        guard_res = evaluate_guard_path(proj, "src/features/auth/IntegrarSsoCorporativo.tsx")
        self.assertEqual(guard_res["decision"], "allow")

        # Validacion completa en verde
        self.assertTrue(run_check(proj, strict_backlog=True))

    def test_config_backlog_mode_multi_file_and_resolve_from_items(self):
        proj = self._init_project("cfg-multi-app")
        cfg_file = proj / ".spec" / "config.yaml"
        cfg_txt = cfg_file.read_text(encoding="utf-8") + "\nbacklog:\n  mode: multi-file\n"
        cfg_file.write_text(cfg_txt, encoding="utf-8")

        req_id = run_new_req(
            proj,
            title="Corregir aria-label en header",
            domain="nav",
            impact="PATCH",
            target_version="v1.0.1",
        )
        self.assertEqual(req_id, "REQ-UI-NAV-001")
        item_file = proj / "docs" / "backlog" / "items" / "REQ-UI-NAV-001.md"
        self.assertTrue(item_file.is_file())
        self.assertEqual(len(collect_active_requirements(proj / "docs" / "backlog")), 1)

        # Resolver desde items/ debe eliminar el archivo, resincronizar SYNC:ITEMS y archivar en changelog.md
        self.assertTrue(run_resolve(proj, "REQ-UI-NAV-001", auto_bump=True))
        self.assertFalse(item_file.exists())
        pending_txt = (proj / "docs" / "backlog" / "pending.md").read_text(encoding="utf-8")
        self.assertIn("_Sin requerimientos activos._", pending_txt)
        changelog_txt = (proj / "docs" / "backlog" / "changelog.md").read_text(encoding="utf-8")
        self.assertIn("REQ-UI-NAV-001", changelog_txt)

    def test_check_detects_sync_items_drift_warn_and_strict_error(self):
        proj = self._init_project("drift-app")
        req_id = run_new_req(
            proj,
            title="Corregir tabIndex en modal",
            domain="core",
            impact="PATCH",
            target_version="v1.0.1",
            per_file=True,
        )
        self.assertEqual(req_id, "REQ-UI-CORE-001")

        # Introducir drift manual en <!-- SYNC:ITEMS:START/END --> sin romper el enlace relativo
        pending_file = proj / "docs" / "backlog" / "pending.md"
        corrupted = pending_file.read_text(encoding="utf-8").replace(
            "Corregir tabIndex en modal", "Titulo desincronizado"
        )
        pending_file.write_text(corrupted, encoding="utf-8")

        # Modo normal: [WARN] pero exit True
        self.assertTrue(run_check(proj, strict_backlog=False))
        # Modo estricto: [ERROR] y exit False
        self.assertFalse(run_check(proj, strict_backlog=True))

        # Resincronizar corrige el drift
        run_sync_index(proj)
        self.assertTrue(run_check(proj, strict_backlog=True))


if __name__ == "__main__":
    unittest.main()
