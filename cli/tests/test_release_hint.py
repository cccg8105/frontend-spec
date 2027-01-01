import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parent.parent
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.new_req_cmd import run_new_req
from frontend_spec.commands.resolve_cmd import run_resolve


class TestReleaseHint(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _init_project(self, name: str = "release-hint-app") -> Path:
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

    def _resolve_captured(self, proj: Path, req_id: str, auto_bump: bool = False):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ok = run_resolve(proj, req_id, auto_bump=auto_bump)
        return ok, buf.getvalue()

    def test_intermediate_item_emits_info_without_release_hint(self):
        proj = self._init_project("intermediate-app")
        self.assertTrue(
            run_new_req(proj, "Primera tarea", "core", "MINOR", target_version="v1.1.0")
        )
        self.assertTrue(
            run_new_req(proj, "Segunda tarea", "core", "PATCH", target_version="v1.1.0")
        )

        ok, out = self._resolve_captured(proj, "REQ-UI-CORE-001", auto_bump=False)
        self.assertTrue(ok, out)
        self.assertNotIn("[RELEASE-HINT]", out)
        self.assertIn(
            "[INFO] Quedan 1 requerimiento(s) activo(s) en v1.1.0 antes del corte de release.",
            out,
        )

    def test_final_item_in_milestone_emits_release_hint(self):
        proj = self._init_project("final-milestone-app")
        self.assertTrue(
            run_new_req(proj, "Unica tarea v1.1.0", "core", "MINOR", target_version="v1.1.0")
        )
        self.assertTrue(
            run_new_req(proj, "Tarea futura v1.2.0", "core", "MINOR", target_version="v1.2.0")
        )

        ok, out = self._resolve_captured(proj, "REQ-UI-CORE-001", auto_bump=False)
        self.assertTrue(ok, out)
        self.assertIn("[RELEASE-HINT] Hito v1.1.0 listo para corte de release.", out)
        self.assertIn('git tag -a v1.1.0 -m "Release v1.1.0"', out)
        self.assertIn("git push origin main --follow-tags", out)
        self.assertIn("gh release create v1.1.0 --generate-notes", out)
        self.assertNotIn("[INFO] Quedan", out)

    def test_bump_flag_emits_release_hint(self):
        proj = self._init_project("bump-hint-app")
        self.assertTrue(
            run_new_req(proj, "Primera tarea v1.2.0", "core", "MINOR", target_version="v1.2.0")
        )
        self.assertTrue(
            run_new_req(proj, "Segunda tarea v1.2.0", "core", "PATCH", target_version="v1.2.0")
        )

        ok, out = self._resolve_captured(proj, "REQ-UI-CORE-001", auto_bump=True)
        self.assertTrue(ok, out)
        self.assertIn("[RELEASE-HINT] Hito v1.2.0 listo para corte de release.", out)
        self.assertIn('git tag -a v1.2.0 -m "Release v1.2.0"', out)
        self.assertIn("git push origin main --follow-tags", out)
        self.assertIn("gh release create v1.2.0 --generate-notes", out)
        self.assertNotIn("[INFO] Quedan", out)


if __name__ == "__main__":
    unittest.main()
