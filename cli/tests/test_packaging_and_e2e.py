import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CLI_MAIN = REPO_ROOT / "cli" / "main.py"
if str(REPO_ROOT / "cli") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "cli"))

from frontend_spec import __version__
from frontend_spec.commands.check_cmd import run_check
from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.update_cmd import detect_installed_harnesses, run_update


class TestPackagingAndE2E(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_cli_subprocess_exit_codes_and_version(self):
        ver = subprocess.run(
            [sys.executable, str(CLI_MAIN), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(ver.returncode, 0)
        self.assertIn(__version__, ver.stdout)

        # check sin init -> exit code 1
        fail_chk = subprocess.run(
            [sys.executable, str(CLI_MAIN), "check", "--dir", str(self.tmp)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(fail_chk.returncode, 1)

        # init -> req:new sin titulo -> resolve inexistente
        ok_init = subprocess.run(
            [sys.executable, str(CLI_MAIN), "init", "--dir", str(self.tmp), "--harness", "antigravity"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(ok_init.returncode, 0)

        bad_req = subprocess.run(
            [sys.executable, str(CLI_MAIN), "req:new", "--dir", str(self.tmp)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(bad_req.returncode, 1)

        bad_res = subprocess.run(
            [sys.executable, str(CLI_MAIN), "resolve", "REQ-UI-NONE-999", "--dir", str(self.tmp)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(bad_res.returncode, 1)

    def test_pilot_project_sample_dashboard_ui_passes_check(self):
        pilot_dir = REPO_ROOT / "examples" / "sample-dashboard-ui"
        self.assertTrue(pilot_dir.is_dir(), "Falta el proyecto piloto examples/sample-dashboard-ui")
        self.assertTrue((pilot_dir / ".spec" / "bootstrap-report.md").exists())
        self.assertTrue(run_check(pilot_dir))

    def test_installed_wheel_layout_resolves_bundled_assets(self):
        pkg_root = self.tmp / "site_pkg" / "frontend_spec"
        shutil.copytree(REPO_ROOT / "cli" / "frontend_spec", pkg_root)
        shutil.copytree(REPO_ROOT / "templates", pkg_root / "templates")
        shutil.copytree(REPO_ROOT / "harnesses", pkg_root / "harnesses")
        shutil.copytree(REPO_ROOT / "schemas", pkg_root / "schemas")

        target = self.tmp / "consumer"
        res = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; sys.path.insert(0, sys.argv[1]); from frontend_spec.__main__ import main; sys.argv=['frontend-spec', 'init', '--dir', sys.argv[2], '--harness', 'antigravity']; main()",
                str(self.tmp / "site_pkg"),
                str(target),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((target / ".spec" / "config.yaml").exists())
        self.assertTrue((target / ".agents" / "skills" / "frontend-spec" / "SKILL.md").exists())
        self.assertTrue(run_check(target))

    def test_update_migrates_legacy_antigravity_gemini_to_agents(self):
        proj = self.tmp / "legacy-ag"
        run_init(proj, harness="antigravity")

        # Simular instalacion legacy en .gemini/ con texto personalizado fuera de marcadores
        legacy_rules = proj / ".gemini" / "rules"
        legacy_skills = proj / ".gemini" / "skills"
        legacy_rules.mkdir(parents=True, exist_ok=True)
        (legacy_skills / "frontend-spec").mkdir(parents=True, exist_ok=True)
        (legacy_skills / "frontend-bootstrap").mkdir(parents=True, exist_ok=True)
        (legacy_skills / "frontend-spec" / "SKILL.md").write_text("# legacy", encoding="utf-8")
        (legacy_skills / "frontend-bootstrap" / "SKILL.md").write_text("# legacy", encoding="utf-8")

        new_rule = proj / ".agents" / "rules" / "frontend-spec.md"
        legacy_rule = legacy_rules / "frontend-spec.md"
        legacy_content = new_rule.read_text(encoding="utf-8") + "\n<!-- Custom User Rule -->\nMi regla propia de equipo.\n"
        legacy_rule.write_text(legacy_content, encoding="utf-8")
        shutil.rmtree(proj / ".agents")

        # Agregar archivo ajeno del usuario que NUNCA debe eliminarse
        custom_rule = legacy_rules / "custom.md"
        custom_rule.write_text("# Regla personal no gestionada\n", encoding="utf-8")

        self.assertIn("antigravity", detect_installed_harnesses(proj))

        # 1. dry-run: cero cambios en disco
        self.assertTrue(run_update(proj, dry_run=True))
        self.assertFalse((proj / ".agents").exists())
        self.assertTrue(legacy_rule.exists())
        self.assertTrue((legacy_skills / "frontend-spec").exists())
        self.assertTrue(custom_rule.exists())

        # 2. update real: migra preservando texto del usuario, elimina solo gestionados, conserva custom.md
        self.assertTrue(run_update(proj, dry_run=False))
        self.assertTrue(new_rule.exists())
        migrated_txt = new_rule.read_text(encoding="utf-8")
        self.assertIn("Mi regla propia de equipo.", migrated_txt)
        self.assertIn(".agents/skills/frontend-bootstrap/SKILL.md", migrated_txt)
        self.assertTrue((proj / ".agents" / "skills" / "frontend-spec" / "SKILL.md").exists())
        self.assertTrue((proj / ".agents" / "skills" / "frontend-deploy" / "SKILL.md").exists())

        self.assertFalse(legacy_rule.exists())
        self.assertFalse((legacy_skills / "frontend-spec").exists())
        self.assertFalse((legacy_skills / "frontend-bootstrap").exists())
        self.assertFalse(legacy_skills.exists())  # podado por quedar vacio
        self.assertTrue(custom_rule.exists())  # conservado intacto
        self.assertTrue(legacy_rules.exists())  # conservado por contener custom.md
        self.assertTrue((proj / ".gemini").exists())  # conservado por contener rules/custom.md

        # 3. Al eliminar el archivo ajeno y re-ejecutar update sobre un legacy vacio, poda .gemini/ completo
        custom_rule.unlink()
        legacy_rule.write_text("<!-- FRONTEND-SPEC:START -->\nold\n<!-- FRONTEND-SPEC:END -->\n", encoding="utf-8")
        self.assertTrue(run_update(proj, dry_run=False))
        self.assertFalse((proj / ".gemini").exists())
        self.assertIn("Mi regla propia de equipo.", new_rule.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
