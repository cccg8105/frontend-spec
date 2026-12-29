import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CLI_DIR.parent
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.update_cmd import run_update

SHARED_STOP_SCRIPT = REPO_ROOT / "templates" / ".spec" / "hooks" / "spec_stop_check.py"
ANTIGRAVITY_STOP_SCRIPT = REPO_ROOT / "templates" / ".agents" / "hooks" / "spec_stop_check.py"


class TestStopHookAndPromptAlignment(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _init_project_with_shim(self, name: str = "stop-app", harness: str = "antigravity") -> Path:
        proj = self.tmp / name
        proj.mkdir(parents=True, exist_ok=True)
        run_init(proj, harness=harness, ecosystem="react-vite", mode="greenfield")
        local_main = proj / "cli" / "main.py"
        local_main.parent.mkdir(parents=True, exist_ok=True)
        local_main.write_text(
            f"import sys\nsys.path.insert(0, r'{CLI_DIR}')\nfrom frontend_spec.__main__ import main\nif __name__ == '__main__':\n    main()\n",
            encoding="utf-8",
        )
        return proj

    def _isolated_env(self, proj: Path) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if k.upper() != "PATH"}
        env["PATH"] = ""
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["CLAUDE_PROJECT_DIR"] = str(proj)
        return env

    def _set_stop_check_enabled(self, proj: Path, value: str) -> None:
        cfg_path = proj / ".spec" / "config.yaml"
        text = cfg_path.read_text(encoding="utf-8")
        if "stop_check_enabled:" in text:
            text = re.sub(
                r"(?m)^(\s*stop_check_enabled:\s*).*$",
                rf"\g<1>{value}",
                text,
            )
        else:
            text += f"\nhooks:\n  stop_check_enabled: {value}\n"
        cfg_path.write_text(text, encoding="utf-8")

    def _break_spec(self, proj: Path) -> None:
        idx = proj / "docs" / "functional" / "index.md"
        idx.write_text(
            idx.read_text(encoding="utf-8") + "\n- [Enlace roto](./no-existe.md)\n",
            encoding="utf-8",
        )

    def _run_hook(
        self,
        script_path: Path,
        fmt: str,
        payload: str,
        env: dict[str, str],
        extra_args: list[str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        cmd = [sys.executable, "-B", str(script_path), "--format", fmt]
        if extra_args:
            cmd.extend(extra_args)
        return subprocess.run(
            cmd,
            input=payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def test_stop_hook_templates_byte_identical_and_lf_only(self):
        self.assertTrue(SHARED_STOP_SCRIPT.is_file())
        self.assertTrue(ANTIGRAVITY_STOP_SCRIPT.is_file())
        raw_shared = SHARED_STOP_SCRIPT.read_bytes()
        raw_ag = ANTIGRAVITY_STOP_SCRIPT.read_bytes()
        self.assertEqual(raw_shared, raw_ag)
        self.assertNotIn(b"\r\n", raw_shared)
        self.assertNotIn(b"\r\n", raw_ag)

    def test_stop_hook_clean_project_all_formats_return_empty_json(self):
        proj = self._init_project_with_shim("clean-app", harness="claude")
        env = self._isolated_env(proj)
        script = proj / ".spec" / "hooks" / "spec_stop_check.py"
        self.assertTrue(script.is_file())
        self.assertEqual(script.read_bytes(), SHARED_STOP_SCRIPT.read_bytes())

        base_event = json.dumps({"cwd": str(proj), "workspacePaths": [str(proj)]})
        for fmt in ("antigravity", "claude", "cursor", "grok"):
            proc = self._run_hook(script, fmt, base_event, env)
            self.assertEqual(proc.returncode, 0, f"format={fmt} stderr={proc.stderr}")
            self.assertEqual(json.loads(proc.stdout), {}, f"format={fmt} stdout={proc.stdout}")

    def test_stop_hook_broken_spec_emits_exact_harness_response(self):
        proj = self._init_project_with_shim("broken-app", harness="antigravity")
        self._break_spec(proj)
        env = self._isolated_env(proj)
        script = proj / ".agents" / "hooks" / "spec_stop_check.py"
        self.assertTrue(script.is_file())
        self.assertEqual(script.read_bytes(), ANTIGRAVITY_STOP_SCRIPT.read_bytes())

        base_event = json.dumps({"cwd": str(proj), "workspacePaths": [str(proj)]})

        # antigravity -> exit 0 + {"decision": "continue", "reason": ...}
        p_ag = self._run_hook(script, "antigravity", base_event, env)
        self.assertEqual(p_ag.returncode, 0)
        out_ag = json.loads(p_ag.stdout)
        self.assertEqual(out_ag["decision"], "continue")
        self.assertIn("Stop check fallo", out_ag["reason"])

        # claude -> exit 0 + {"decision": "block", "reason": ...}
        p_cl = self._run_hook(script, "claude", base_event, env)
        self.assertEqual(p_cl.returncode, 0)
        out_cl = json.loads(p_cl.stdout)
        self.assertEqual(out_cl["decision"], "block")
        self.assertIn("Stop check fallo", out_cl["reason"])

        # cursor -> exit 0 + {"followup_message": ...}
        p_cu = self._run_hook(script, "cursor", base_event, env)
        self.assertEqual(p_cu.returncode, 0)
        out_cu = json.loads(p_cu.stdout)
        self.assertIn("followup_message", out_cu)
        self.assertIn("Stop check fallo", out_cu["followup_message"])

        # grok -> exit 2 + stderr
        p_gr = self._run_hook(script, "grok", base_event, env)
        self.assertEqual(p_gr.returncode, 2)
        self.assertIn("Stop check fallo", p_gr.stderr)

    def test_stop_hook_anti_loop_guards_return_empty_json(self):
        proj = self._init_project_with_shim("loop-guard-app", harness="claude")
        self._break_spec(proj)
        env = self._isolated_env(proj)
        script = proj / ".spec" / "hooks" / "spec_stop_check.py"

        cases = [
            ("antigravity", {"cwd": str(proj), "continuationActive": True}),
            ("antigravity", {"cwd": str(proj), "terminationReason": "USER_CANCELED"}),
            ("claude", {"cwd": str(proj), "stop_hook_active": True}),
            ("claude", {"cwd": str(proj), "continuationActive": True}),
            ("grok", {"cwd": str(proj), "stop_hook_active": True}),
            ("cursor", {"cwd": str(proj), "loop_count": 1}),
            ("cursor", {"cwd": str(proj), "status": "aborted"}),
            ("cursor", {"cwd": str(proj), "status": "error"}),
            ("cursor", {"cwd": str(proj), "stop_hook_active": True}),
        ]
        for fmt, event in cases:
            proc = self._run_hook(script, fmt, json.dumps(event), env)
            self.assertEqual(proc.returncode, 0, f"fmt={fmt} event={event} stderr={proc.stderr}")
            self.assertEqual(
                json.loads(proc.stdout),
                {},
                f"Expected loop guard skip for fmt={fmt} event={event}, got {proc.stdout}",
            )

    def test_stop_hook_disabled_invalid_json_and_unknown_flags_fail_open(self):
        proj = self._init_project_with_shim("disabled-app", harness="claude")
        self._break_spec(proj)
        env = self._isolated_env(proj)
        script = proj / ".spec" / "hooks" / "spec_stop_check.py"

        # stop_check_enabled: false
        self._set_stop_check_enabled(proj, "false")
        event = json.dumps({"cwd": str(proj)})
        for fmt in ("antigravity", "claude", "cursor", "grok"):
            proc = self._run_hook(script, fmt, event, env)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(json.loads(proc.stdout), {})

        # invalid JSON and unknown flags -> exit 0 + {} (never exit 2)
        self._set_stop_check_enabled(proj, "true")
        for fmt in ("antigravity", "claude", "cursor", "grok"):
            p_bad = self._run_hook(
                script, fmt, "{invalid-json", env, extra_args=["--unknown-flag", "value"]
            )
            self.assertEqual(p_bad.returncode, 0, f"fmt={fmt} stderr={p_bad.stderr}")
            self.assertEqual(json.loads(p_bad.stdout), {})

        p_empty = self._run_hook(script, "grok", "   ", env, extra_args=["--bogus"])
        self.assertEqual(p_empty.returncode, 0)
        self.assertEqual(json.loads(p_empty.stdout), {})

    def test_safe_merge_preserves_foreign_hooks_and_respects_dry_run(self):
        # 1. Antigravity (.agents/hooks.json)
        ag_proj = self.tmp / "ag-merge"
        run_init(ag_proj, harness="antigravity", ecosystem="react-vite", mode="greenfield")
        ag_hooks = ag_proj / ".agents" / "hooks.json"
        custom_ag = {
            "user-hook": {"Stop": [{"type": "command", "command": "echo user-ag"}]},
            "frontend-spec-backlog-guard": {"enabled": False, "PreToolUse": []},
        }
        ag_hooks.write_text(json.dumps(custom_ag, indent=2), encoding="utf-8")
        before_ag = ag_hooks.read_text(encoding="utf-8")
        ag_stop = ag_proj / ".agents" / "hooks" / "spec_stop_check.py"
        ag_stop.write_text("# stale\n", encoding="utf-8")

        self.assertTrue(run_update(ag_proj, harness="antigravity", dry_run=True))
        self.assertEqual(ag_hooks.read_text(encoding="utf-8"), before_ag)
        self.assertEqual(ag_stop.read_text(encoding="utf-8"), "# stale\n")

        self.assertTrue(run_update(ag_proj, harness="antigravity", dry_run=False))
        merged_ag = json.loads(ag_hooks.read_text(encoding="utf-8"))
        self.assertEqual(merged_ag["user-hook"], custom_ag["user-hook"])
        self.assertFalse(merged_ag["frontend-spec-backlog-guard"]["enabled"])
        self.assertTrue(len(merged_ag["frontend-spec-backlog-guard"]["PreToolUse"]) == 1)
        self.assertIn(
            "spec_stop_check.py --format antigravity",
            merged_ag["frontend-spec-backlog-guard"]["Stop"][0]["command"],
        )
        self.assertEqual(ag_stop.read_bytes(), ANTIGRAVITY_STOP_SCRIPT.read_bytes())

        # 2. Claude (.claude/settings.json)
        cl_proj = self.tmp / "cl-merge"
        run_init(cl_proj, harness="claude", ecosystem="react-vite", mode="greenfield")
        cl_settings = cl_proj / ".claude" / "settings.json"
        custom_cl = {
            "permissions": {"allow": ["Read"]},
            "env": {"FOO": "bar"},
            "mcpServers": {"demo": {"command": "npx"}},
            "hooks": {
                "PreToolUse": [
                    {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo foreign-pre"}]}
                ],
                "Stop": [
                    {"matcher": "", "hooks": [{"type": "command", "command": "echo foreign-stop"}]},
                    {
                        "matcher": "",
                        "hooks": [{"type": "command", "command": "python old/spec_stop_check.py --format claude"}],
                    },
                ],
            },
        }
        cl_settings.write_text(json.dumps(custom_cl, indent=2), encoding="utf-8")
        before_cl = cl_settings.read_text(encoding="utf-8")
        self.assertTrue(run_update(cl_proj, harness="claude", dry_run=True))
        self.assertEqual(cl_settings.read_text(encoding="utf-8"), before_cl)

        self.assertTrue(run_update(cl_proj, harness="claude", dry_run=False))
        merged_cl = json.loads(cl_settings.read_text(encoding="utf-8"))
        self.assertEqual(merged_cl["permissions"], custom_cl["permissions"])
        self.assertEqual(merged_cl["env"], custom_cl["env"])
        self.assertEqual(merged_cl["mcpServers"], custom_cl["mcpServers"])
        self.assertEqual(len(merged_cl["hooks"]["PreToolUse"]), 2)
        self.assertEqual(len(merged_cl["hooks"]["Stop"]), 2)
        self.assertEqual(merged_cl["hooks"]["Stop"][0], custom_cl["hooks"]["Stop"][0])
        self.assertIn(
            "spec_stop_check.py --format claude",
            merged_cl["hooks"]["Stop"][1]["hooks"][0]["command"],
        )

        # 3. Cursor (.cursor/hooks.json)
        cu_proj = self.tmp / "cu-merge"
        run_init(cu_proj, harness="cursor", ecosystem="react-vite", mode="greenfield")
        cu_hooks = cu_proj / ".cursor" / "hooks.json"
        custom_cu = {
            "hooks": {
                "afterFileEdit": [{"command": "echo after"}],
                "preToolUse": [{"matcher": "Shell", "command": "echo foreign-pre"}],
                "stop": [{"command": "echo foreign-stop"}],
            }
        }
        cu_hooks.write_text(json.dumps(custom_cu, indent=2), encoding="utf-8")
        before_cu = cu_hooks.read_text(encoding="utf-8")
        self.assertTrue(run_update(cu_proj, harness="cursor", dry_run=True))
        self.assertEqual(cu_hooks.read_text(encoding="utf-8"), before_cu)

        self.assertTrue(run_update(cu_proj, harness="cursor", dry_run=False))
        merged_cu = json.loads(cu_hooks.read_text(encoding="utf-8"))
        self.assertEqual(merged_cu["version"], 1)
        self.assertEqual(merged_cu["hooks"]["afterFileEdit"], custom_cu["hooks"]["afterFileEdit"])
        self.assertEqual(len(merged_cu["hooks"]["preToolUse"]), 2)
        self.assertEqual(len(merged_cu["hooks"]["stop"]), 2)
        self.assertEqual(merged_cu["hooks"]["stop"][0], custom_cu["hooks"]["stop"][0])
        self.assertIn("spec_stop_check.py --format cursor", merged_cu["hooks"]["stop"][1]["command"])

        # 4. Grok (.grok/hooks/frontend-spec-backlog-guard.json)
        gr_proj = self.tmp / "gr-merge"
        run_init(gr_proj, harness="grok", ecosystem="react-vite", mode="greenfield")
        gr_hook = gr_proj / ".grok" / "hooks" / "frontend-spec-backlog-guard.json"
        gr_data = json.loads(gr_hook.read_text(encoding="utf-8"))
        self.assertIn(
            "spec_backlog_guard.py --format grok",
            gr_data["hooks"]["PreToolUse"][0]["hooks"][0]["command"],
        )
        self.assertIn(
            "spec_stop_check.py --format grok",
            gr_data["hooks"]["Stop"][0]["hooks"][0]["command"],
        )
        gr_hook.write_text("{}", encoding="utf-8")
        self.assertTrue(run_update(gr_proj, harness="grok", dry_run=True))
        self.assertEqual(gr_hook.read_text(encoding="utf-8"), "{}")
        self.assertTrue(run_update(gr_proj, harness="grok", dry_run=False))
        gr_restored = json.loads(gr_hook.read_text(encoding="utf-8"))
        self.assertIn(
            "spec_stop_check.py --format grok",
            gr_restored["hooks"]["Stop"][0]["hooks"][0]["command"],
        )

    def test_prompts_skills_harnesses_and_commands_aligned_anti_doc_drift(self):
        required_files = [
            REPO_ROOT / "agent-prompts" / "AGENTS.md",
            REPO_ROOT / "agent-prompts" / "commands" / "04_execute_requirement.md",
            REPO_ROOT / "templates" / ".spec" / "skills" / "frontend-spec" / "SKILL.md",
            REPO_ROOT / "harnesses" / "antigravity" / "rules" / "frontend-spec.md",
            REPO_ROOT / "harnesses" / "claude" / "CLAUDE.md",
            REPO_ROOT / "harnesses" / "cursor" / "rules" / "frontend-spec.mdc",
            REPO_ROOT / "harnesses" / "windsurf" / ".windsurfrules",
            REPO_ROOT / "templates" / ".claude" / "commands" / "ui-resolve.md",
            REPO_ROOT / "templates" / ".windsurf" / "workflows" / "ui-execute.md",
        ]
        required_tokens = [
            "fspec sync",
            "fspec check",
            "[x]",
            "Pre-Resolve",
            "fspec resolve",
            "/code-review",
            "graphify update",
            "graphify-out/",
            "Stop",
        ]
        for path in required_files:
            text = path.read_text(encoding="utf-8")
            for token in required_tokens:
                self.assertIn(
                    token,
                    text,
                    f"Missing required token {token!r} in {path.relative_to(REPO_ROOT).as_posix()}",
                )


if __name__ == "__main__":
    unittest.main()
