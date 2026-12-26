import json
import os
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

from frontend_spec.commands.check_cmd import evaluate_guard_path
from frontend_spec.commands.init_cmd import run_init
from frontend_spec.commands.update_cmd import detect_installed_harnesses, run_update

GUARD_SCRIPT_SRC = REPO_ROOT / "templates" / ".agents" / "hooks" / "spec_backlog_guard.py"
SHARED_GUARD_SCRIPT_SRC = REPO_ROOT / "templates" / ".spec" / "hooks" / "spec_backlog_guard.py"


class TestPreToolUseBacklogGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _init_project(self, name: str = "app") -> Path:
        proj = self.tmp / name
        proj.mkdir(parents=True, exist_ok=True)
        run_init(proj, harness="antigravity", ecosystem="react-vite", mode="greenfield")
        return proj

    def _write_pending(self, proj: Path, body: str) -> None:
        (proj / "docs" / "backlog" / "pending.md").write_text(body, encoding="utf-8")

    def _set_hook_mode(self, proj: Path, mode: str) -> None:
        cfg_path = proj / ".spec" / "config.yaml"
        txt = cfg_path.read_text(encoding="utf-8")
        if "pre_tool_use_mode:" in txt:
            import re

            txt = re.sub(
                r"(?m)^(\s*pre_tool_use_mode:\s*).*$",
                rf"\g<1>{mode}",
                txt,
            )
        else:
            txt += f"\nhooks:\n  pre_tool_use_mode: {mode}\n"
        cfg_path.write_text(txt, encoding="utf-8")

    def test_non_source_and_outside_paths_allowed(self):
        proj = self._init_project()
        self._write_pending(proj, "# Backlog\n\n## Milestone v0.2.0\n")

        for rel in (
            "docs/functional/index.md",
            ".agents/rules/frontend-spec.md",
            "README.md",
            "vite.config.ts",
        ):
            res = evaluate_guard_path(proj, rel)
            self.assertEqual(res, {"decision": "allow"}, f"Expected allow for {rel}")

        outside = (self.tmp / "external" / "src" / "App.tsx").resolve()
        res_out = evaluate_guard_path(proj, str(outside))
        self.assertEqual(res_out, {"decision": "allow"})

    def test_source_file_without_active_req_denied_with_req_new_guidance(self):
        proj = self._init_project()
        self._write_pending(
            proj,
            "# Backlog\n\n## Milestone v0.2.0\n\n```markdown\n### [REQ-UI-FAKE-001] Ejemplo\n- **Versión Objetivo:** `v0.2.0`\n- `src/components/App.tsx` [MODIFY]\n```\n",
        )

        res = evaluate_guard_path(proj, r"src\components\App.tsx")
        self.assertEqual(res["decision"], "deny")
        self.assertEqual(set(res.keys()), {"decision", "reason"})
        self.assertIn("fspec req:new", res["reason"])
        self.assertIn("--impact PATCH", res["reason"])
        self.assertIn("--version vX.Y.Z", res["reason"])
        self.assertNotIn("--title", res["reason"])
        self.assertIn("src/components/App.tsx", res["reason"])

    def test_source_file_with_unmatched_active_req_denied_with_boundary_guidance(self):
        proj = self._init_project()
        self._write_pending(
            proj,
            """# Backlog

## Milestone v0.2.0

### [REQ-UI-AUTH-001] Formulario de acceso
- **Prioridad:** P1
- **Tipo:** Hotfix (PATCH - Fast-Track)
- **Versión Objetivo:** `v0.2.0`
- **Referencia Funcional:** `N/A (PATCH / Fast-Track)`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `src/features/auth/LoginForm.tsx` [NEW]
- **Restricciones:**
  - Sin secretos

#### Criterios de Aceptación:
- [ ] Login funcional
""",
        )

        res = evaluate_guard_path(proj, "src/features/billing/InvoiceTable.tsx")
        self.assertEqual(res["decision"], "deny")
        self.assertEqual(set(res.keys()), {"decision", "reason"})
        self.assertIn("REQ-UI-AUTH-001", res["reason"])
        self.assertIn("Fronteras y Artefactos", res["reason"])
        self.assertIn("src/features/billing/InvoiceTable.tsx", res["reason"])

    def test_dot_prefixed_artifact_path_preserved(self):
        proj = self._init_project()
        self._write_pending(
            proj,
            """# Backlog

## Milestone v0.2.0

### [REQ-UI-CORE-002] Configurar Storybook
- **Prioridad:** P2
- **Tipo:** Hotfix (PATCH - Fast-Track)
- **Versión Objetivo:** `v0.2.0`
- **Referencia Funcional:** `N/A (PATCH / Fast-Track)`
- **Referencia Técnica:** `docs/technical/component-hierarchy.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `.storybook/main.ts` [MODIFY]
""",
        )
        res = evaluate_guard_path(proj, ".storybook/main.ts")
        self.assertEqual(res, {"decision": "allow"})

    def test_source_file_matching_req_with_missing_or_invalid_target_version(self):
        proj = self._init_project()
        for bad_version_line in (
            "",
            "- **Versión Objetivo:** ``",
            "- **Versión Objetivo:** `TBD`",
            "- **Versión Objetivo:** `vX.Y.Z`",
        ):
            self._write_pending(
                proj,
                f"""# Backlog

## Milestone v0.2.0

### [REQ-UI-CORE-001] Boton principal
- **Prioridad:** P2
- **Tipo:** Hotfix (PATCH - Fast-Track)
{bad_version_line}
- **Referencia Funcional:** `N/A (PATCH / Fast-Track)`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `src/components/Button.tsx` [NEW]
- **Restricciones:**
  - Usar tokens

#### Criterios de Aceptación:
- [ ] Test en verde
""",
            )
            res = evaluate_guard_path(proj, "src/components/Button.tsx")
            self.assertEqual(res["decision"], "deny", f"Expected deny for version line: {bad_version_line!r}")
            self.assertEqual(set(res.keys()), {"decision", "reason"})
            self.assertIn("REQ-UI-CORE-001", res["reason"])
            self.assertIn("SemVer", res["reason"])

    def test_source_file_matching_req_with_valid_semver_allowed(self):
        proj = self._init_project()
        for valid_ver in ("v0.2.0", "1.4.2", "v2.0.0-rc.1"):
            self._write_pending(
                proj,
                f"""# Backlog

## Milestone {valid_ver}

### [REQ-UI-CORE-001] Boton principal
- **Prioridad:** P2
- **Tipo:** Hotfix (PATCH - Fast-Track)
- **Versión Objetivo:** `{valid_ver}`
- **Referencia Funcional:** `N/A (PATCH / Fast-Track)`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `src/components/Button.tsx` [NEW]
- **Restricciones:**
  - Usar tokens

#### Criterios de Aceptación:
- [ ] Test en verde
""",
            )
            self.assertEqual(
                evaluate_guard_path(proj, "src/components/Button.tsx"),
                {"decision": "allow"},
                f"Expected allow for valid SemVer {valid_ver}",
            )

    def test_hook_mode_config_and_cli_override(self):
        proj = self._init_project()
        self._write_pending(proj, "# Backlog\n\n## Milestone v0.2.0\n")

        self._set_hook_mode(proj, "ask")
        res_ask = evaluate_guard_path(proj, "src/App.tsx")
        self.assertEqual(res_ask["decision"], "ask")
        self.assertIn("reason", res_ask)

        self._set_hook_mode(proj, "off")
        self.assertEqual(evaluate_guard_path(proj, "src/App.tsx"), {"decision": "allow"})

        # CLI --guard-path y --hook-mode override
        cli_main = CLI_DIR / "main.py"
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(cli_main),
                "check",
                "--dir",
                str(proj),
                "--guard-path",
                "src/App.tsx",
                "--hook-mode",
                "deny",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["decision"], "deny")
        self.assertIn("reason", payload)

    def test_spec_backlog_guard_subprocess_e2e_and_fail_open(self):
        proj = self._init_project()
        self._write_pending(proj, "# Backlog\n\n## Milestone v0.2.0\n")

        installed_guard = proj / ".agents" / "hooks" / "spec_backlog_guard.py"
        self.assertTrue(installed_guard.is_file())
        self.assertEqual(
            installed_guard.read_text(encoding="utf-8"),
            GUARD_SCRIPT_SRC.read_text(encoding="utf-8"),
        )

        # Shim local cli/main.py que apunta al CLI real del repositorio (no requiere fspec global)
        local_main = proj / "cli" / "main.py"
        local_main.parent.mkdir(parents=True, exist_ok=True)
        local_main.write_text(
            f"import sys\nsys.path.insert(0, r'{CLI_DIR}')\nfrom frontend_spec.__main__ import main\nif __name__ == '__main__':\n    main()\n",
            encoding="utf-8",
        )

        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper() != "PATH"
        }
        env["PATH"] = ""
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        # 1. JSON invalido -> fail-open allow, exit 0
        proc_bad = subprocess.run(
            [sys.executable, "-B", str(installed_guard)],
            input="{invalid-json",
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self.assertEqual(proc_bad.returncode, 0)
        self.assertEqual(json.loads(proc_bad.stdout), {"decision": "allow"})

        # 2. Edicion de codigo fuente sin REQ-UI-* -> deny con reason camelCase
        hook_input = json.dumps(
            {
                "cwd": str(proj),
                "workspacePaths": [str(proj)],
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": str(proj / "src" / "features" / "core" / "Panel.tsx")},
                },
            }
        )
        proc_deny = subprocess.run(
            [sys.executable, "-B", str(installed_guard)],
            input=hook_input,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self.assertEqual(proc_deny.returncode, 0, proc_deny.stderr)
        out_deny = json.loads(proc_deny.stdout)
        self.assertEqual(out_deny["decision"], "deny")
        self.assertEqual(set(out_deny.keys()), {"decision", "reason"})
        self.assertIn("fspec req:new", out_deny["reason"])

        # 3. Registrar REQ-UI-* valido y re-ejecutar -> allow estricto sin reason
        self._write_pending(
            proj,
            """# Backlog

## Milestone v0.2.0

### [REQ-UI-CORE-001] Panel principal
- **Prioridad:** P2
- **Tipo:** Hotfix (PATCH - Fast-Track)
- **Versión Objetivo:** `v0.2.0`
- **Referencia Funcional:** `N/A (PATCH / Fast-Track)`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `src/features/core/Panel.tsx` [NEW]
- **Restricciones:**
  - Usar tokens

#### Criterios de Aceptación:
- [ ] Renderiza panel
""",
        )
        proc_allow = subprocess.run(
            [sys.executable, "-B", str(installed_guard)],
            input=hook_input,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self.assertEqual(proc_allow.returncode, 0, proc_allow.stderr)
        self.assertEqual(json.loads(proc_allow.stdout), {"decision": "allow"})

    def test_update_hooks_json_merge_preserves_user_hooks_enabled_false_invalid_json_and_dry_run(self):
        proj = self._init_project("merge-app")
        hooks_json = proj / ".agents" / "hooks.json"
        self.assertTrue(hooks_json.is_file())
        initial_data = json.loads(hooks_json.read_text(encoding="utf-8"))
        self.assertIn("frontend-spec-backlog-guard", initial_data)

        # 1. Usuario agrega hook ajeno y deshabilita frontend-spec-backlog-guard
        custom_hooks = {
            "user-custom-hook": {
                "PreToolUse": [{"matcher": "run_command", "hooks": [{"type": "command", "command": "echo hi"}]}]
            },
            "frontend-spec-backlog-guard": {
                "enabled": False,
                "PreToolUse": [],
            },
        }
        hooks_json.write_text(json.dumps(custom_hooks, indent=2), encoding="utf-8")
        before_dry = hooks_json.read_text(encoding="utf-8")

        # 2. --dry-run no modifica hooks.json ni el script
        guard_script = proj / ".agents" / "hooks" / "spec_backlog_guard.py"
        guard_script.write_text("# stale script\n", encoding="utf-8")
        self.assertTrue(run_update(proj, harness="antigravity", dry_run=True))
        self.assertEqual(hooks_json.read_text(encoding="utf-8"), before_dry)
        self.assertEqual(guard_script.read_text(encoding="utf-8"), "# stale script\n")

        # 3. update real restaura matcher/script pero preserva user-custom-hook y enabled: false
        self.assertTrue(run_update(proj, harness="antigravity", dry_run=False))
        merged = json.loads(hooks_json.read_text(encoding="utf-8"))
        self.assertIn("user-custom-hook", merged)
        self.assertEqual(merged["user-custom-hook"], custom_hooks["user-custom-hook"])
        self.assertFalse(merged["frontend-spec-backlog-guard"]["enabled"])
        self.assertTrue(len(merged["frontend-spec-backlog-guard"]["PreToolUse"]) > 0)
        self.assertEqual(
            guard_script.read_text(encoding="utf-8"),
            GUARD_SCRIPT_SRC.read_text(encoding="utf-8"),
        )

        # 4. JSON invalido -> no sobrescribir y seguir sin excepcion
        broken_raw = "{not valid json!!!"
        hooks_json.write_text(broken_raw, encoding="utf-8")
        self.assertTrue(run_update(proj, harness="antigravity", dry_run=False))
        self.assertEqual(hooks_json.read_text(encoding="utf-8"), broken_raw)

    def test_multi_harness_guard_script_formats_e2e(self):
        proj = self._init_project("multi-format-app")
        self._write_pending(proj, "# Backlog\n\n## Milestone v0.2.0\n")

        self.assertEqual(
            GUARD_SCRIPT_SRC.read_text(encoding="utf-8"),
            SHARED_GUARD_SCRIPT_SRC.read_text(encoding="utf-8"),
        )

        # Instalar shim local cli/main.py y usar el script compartido .spec/hooks/spec_backlog_guard.py
        run_init(proj, harness="claude", ecosystem="react-vite", mode="greenfield")
        guard_script = proj / ".spec" / "hooks" / "spec_backlog_guard.py"
        self.assertTrue(guard_script.is_file())
        self.assertEqual(
            guard_script.read_text(encoding="utf-8"),
            SHARED_GUARD_SCRIPT_SRC.read_text(encoding="utf-8"),
        )

        local_main = proj / "cli" / "main.py"
        local_main.parent.mkdir(parents=True, exist_ok=True)
        local_main.write_text(
            f"import sys\nsys.path.insert(0, r'{CLI_DIR}')\nfrom frontend_spec.__main__ import main\nif __name__ == '__main__':\n    main()\n",
            encoding="utf-8",
        )

        target_file = str(proj / "src" / "features" / "core" / "Panel.tsx")
        base_env = {k: v for k, v in os.environ.items() if k.upper() != "PATH"}
        base_env["PATH"] = ""
        base_env["PYTHONDONTWRITEBYTECODE"] = "1"
        base_env["CLAUDE_PROJECT_DIR"] = str(proj)

        tool_input_payload = json.dumps({"tool_input": {"file_path": target_file}})
        antigravity_payload = json.dumps(
            {
                "cwd": str(proj),
                "workspacePaths": [str(proj)],
                "toolCall": {"name": "edit_file", "args": {"Path": target_file}},
            }
        )

        cases = (
            ("antigravity", antigravity_payload),
            ("claude", tool_input_payload),
            ("cursor", tool_input_payload),
            ("grok", tool_input_payload),
        )

        # 1. Fail-open en JSON invalido -> exit 0 y allow valido por formato
        for fmt, _ in cases:
            proc_bad = subprocess.run(
                [sys.executable, "-B", str(guard_script), "--format", fmt],
                input="{broken-json",
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=base_env,
            )
            self.assertEqual(proc_bad.returncode, 0, f"format={fmt}: {proc_bad.stderr}")
            if fmt == "claude":
                self.assertEqual(json.loads(proc_bad.stdout), {})
            elif fmt == "cursor":
                self.assertEqual(json.loads(proc_bad.stdout), {"permission": "allow"})
            else:
                self.assertEqual(json.loads(proc_bad.stdout), {"decision": "allow"})

        # 2. Sin REQ-UI-* activo -> deny especifico por formato
        for fmt, payload in cases:
            proc = subprocess.run(
                [sys.executable, "-B", str(guard_script), "--format", fmt],
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=base_env,
            )
            if fmt == "grok":
                self.assertEqual(proc.returncode, 2, f"grok expected exit 2, got {proc.returncode}")
                self.assertIn("fspec req:new", proc.stderr)
            elif fmt == "claude":
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                hso = out["hookSpecificOutput"]
                self.assertEqual(hso["hookEventName"], "PreToolUse")
                self.assertEqual(hso["permissionDecision"], "deny")
                self.assertIn("fspec req:new", hso["permissionDecisionReason"])
            elif fmt == "cursor":
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertEqual(out["permission"], "deny")
                self.assertIn("fspec req:new", out["user_message"])
                self.assertEqual(out["user_message"], out["agent_message"])
            else:
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertEqual(out["decision"], "deny")
                self.assertIn("fspec req:new", out["reason"])

        # 3. Modo ask -> salida especifica por formato (exit 0 en todos)
        self._set_hook_mode(proj, "ask")
        for fmt, payload in cases:
            proc = subprocess.run(
                [sys.executable, "-B", str(guard_script), "--format", fmt],
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=base_env,
            )
            self.assertEqual(proc.returncode, 0, f"format={fmt}: {proc.stderr}")
            out = json.loads(proc.stdout)
            if fmt == "claude":
                hso = out["hookSpecificOutput"]
                self.assertEqual(hso["hookEventName"], "PreToolUse")
                self.assertEqual(hso["permissionDecision"], "ask")
                self.assertIn("fspec req:new", hso["permissionDecisionReason"])
            elif fmt == "cursor":
                self.assertEqual(out["permission"], "ask")
                self.assertIn("fspec req:new", out["user_message"])
                self.assertEqual(out["user_message"], out["agent_message"])
            else:
                self.assertEqual(out["decision"], "ask")
                self.assertIn("fspec req:new", out["reason"])

        # 4. Con REQ-UI-* valido -> allow especifico por formato (exit 0)
        self._set_hook_mode(proj, "deny")
        self._write_pending(
            proj,
            """# Backlog

## Milestone v0.2.0

### [REQ-UI-CORE-001] Panel principal
- **Prioridad:** P2
- **Tipo:** Hotfix (PATCH - Fast-Track)
- **Versión Objetivo:** `v0.2.0`
- **Referencia Funcional:** `N/A (PATCH / Fast-Track)`
- **Referencia Técnica:** `docs/design/tokens-and-themes.md`

#### Fronteras y Artefactos:
- **Artefactos a Modificar / Crear:**
  - `src/features/core/Panel.tsx` [NEW]
- **Restricciones:**
  - Usar tokens

#### Criterios de Aceptación:
- [ ] Renderiza panel
""",
        )
        for fmt, payload in cases:
            proc = subprocess.run(
                [sys.executable, "-B", str(guard_script), "--format", fmt],
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=base_env,
            )
            self.assertEqual(proc.returncode, 0, f"format={fmt}: {proc.stderr}")
            if fmt == "claude":
                self.assertEqual(json.loads(proc.stdout), {})
            elif fmt == "cursor":
                self.assertEqual(json.loads(proc.stdout), {"permission": "allow"})
            else:
                self.assertEqual(json.loads(proc.stdout), {"decision": "allow"})

    def test_claude_settings_merge_preserves_config_skips_invalid_json_and_dry_run(self):
        proj = self.tmp / "claude-merge"
        proj.mkdir(parents=True, exist_ok=True)
        run_init(proj, harness="claude", ecosystem="react-vite", mode="greenfield")

        settings_path = proj / ".claude" / "settings.json"
        shared_guard = proj / ".spec" / "hooks" / "spec_backlog_guard.py"
        self.assertTrue(settings_path.is_file())
        self.assertTrue(shared_guard.is_file())

        custom_settings = {
            "permissions": {"allow": ["Read", "Bash(npm test)"]},
            "env": {"NODE_ENV": "test"},
            "mcpServers": {"github": {"command": "npx"}},
            "hooks": {
                "PostToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": "echo post"}]}],
                "PreToolUse": [
                    {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo foreign"}]},
                    {
                        "matcher": "Edit",
                        "hooks": [{"type": "command", "command": "python old/spec_backlog_guard.py --format claude"}],
                    },
                ],
            },
        }
        settings_path.write_text(json.dumps(custom_settings, indent=2), encoding="utf-8")
        before_dry = settings_path.read_text(encoding="utf-8")
        shared_guard.write_text("# stale\n", encoding="utf-8")

        self.assertTrue(run_update(proj, harness="claude", dry_run=True))
        self.assertEqual(settings_path.read_text(encoding="utf-8"), before_dry)
        self.assertEqual(shared_guard.read_text(encoding="utf-8"), "# stale\n")

        self.assertTrue(run_update(proj, harness="claude", dry_run=False))
        merged = json.loads(settings_path.read_text(encoding="utf-8"))
        self.assertEqual(merged["permissions"], custom_settings["permissions"])
        self.assertEqual(merged["env"], custom_settings["env"])
        self.assertEqual(merged["mcpServers"], custom_settings["mcpServers"])
        self.assertEqual(merged["hooks"]["PostToolUse"], custom_settings["hooks"]["PostToolUse"])
        pre_entries = merged["hooks"]["PreToolUse"]
        self.assertEqual(len(pre_entries), 2)
        self.assertEqual(pre_entries[0], custom_settings["hooks"]["PreToolUse"][0])
        self.assertEqual(pre_entries[1]["matcher"], "Edit|Write|MultiEdit")
        self.assertIn("--format claude", pre_entries[1]["hooks"][0]["command"])
        self.assertEqual(
            shared_guard.read_text(encoding="utf-8"),
            SHARED_GUARD_SCRIPT_SRC.read_text(encoding="utf-8"),
        )

        # JSON invalido -> no sobrescribir
        broken = "{invalid claude json"
        settings_path.write_text(broken, encoding="utf-8")
        self.assertTrue(run_update(proj, harness="claude", dry_run=False))
        self.assertEqual(settings_path.read_text(encoding="utf-8"), broken)

    def test_cursor_hooks_merge_preserves_version_foreign_hooks_invalid_json_and_dry_run(self):
        proj = self.tmp / "cursor-merge"
        proj.mkdir(parents=True, exist_ok=True)
        run_init(proj, harness="cursor", ecosystem="react-vite", mode="greenfield")

        hooks_path = proj / ".cursor" / "hooks.json"
        shared_guard = proj / ".spec" / "hooks" / "spec_backlog_guard.py"
        self.assertTrue(hooks_path.is_file())
        self.assertTrue(shared_guard.is_file())

        custom_hooks = {
            "hooks": {
                "afterFileEdit": [{"command": "echo after"}],
                "preToolUse": [
                    {"matcher": "Shell", "command": "echo foreign-cursor"},
                ],
            }
        }
        hooks_path.write_text(json.dumps(custom_hooks, indent=2), encoding="utf-8")
        before_dry = hooks_path.read_text(encoding="utf-8")

        self.assertTrue(run_update(proj, harness="cursor", dry_run=True))
        self.assertEqual(hooks_path.read_text(encoding="utf-8"), before_dry)

        self.assertTrue(run_update(proj, harness="cursor", dry_run=False))
        merged = json.loads(hooks_path.read_text(encoding="utf-8"))
        self.assertEqual(merged["version"], 1)
        self.assertEqual(merged["hooks"]["afterFileEdit"], custom_hooks["hooks"]["afterFileEdit"])
        pre_entries = merged["hooks"]["preToolUse"]
        self.assertEqual(len(pre_entries), 2)
        self.assertEqual(pre_entries[0], custom_hooks["hooks"]["preToolUse"][0])
        self.assertIn("spec_backlog_guard.py --format cursor", pre_entries[1]["command"])

        # JSON invalido -> no sobrescribir
        broken = "{invalid cursor json"
        hooks_path.write_text(broken, encoding="utf-8")
        self.assertTrue(run_update(proj, harness="cursor", dry_run=False))
        self.assertEqual(hooks_path.read_text(encoding="utf-8"), broken)

    def test_grok_harness_install_autodetect_and_guard_exclusion(self):
        proj = self.tmp / "grok-app"
        proj.mkdir(parents=True, exist_ok=True)
        run_init(proj, harness="grok", ecosystem="react-vite", mode="greenfield")

        grok_hook = proj / ".grok" / "hooks" / "frontend-spec-backlog-guard.json"
        shared_guard = proj / ".spec" / "hooks" / "spec_backlog_guard.py"
        self.assertTrue(grok_hook.is_file())
        self.assertTrue(shared_guard.is_file())

        cfg = json.loads(grok_hook.read_text(encoding="utf-8"))
        self.assertIn("spec_backlog_guard.py --format grok", cfg["hooks"]["PreToolUse"][0]["hooks"][0]["command"])
        self.assertIn("grok", detect_installed_harnesses(proj))

        # .grok/ debe estar excluido de bloqueo de codigo fuente
        self._write_pending(proj, "# Backlog\n\n## Milestone v0.2.0\n")
        self.assertEqual(
            evaluate_guard_path(proj, ".grok/hooks/custom.ts"),
            {"decision": "allow"},
        )

        # update sin --harness auto-detecta grok y respeta dry-run
        grok_hook.write_text("{}", encoding="utf-8")
        self.assertTrue(run_update(proj, dry_run=True))
        self.assertEqual(grok_hook.read_text(encoding="utf-8"), "{}")

        self.assertTrue(run_update(proj, dry_run=False))
        restored = json.loads(grok_hook.read_text(encoding="utf-8"))
        self.assertIn("spec_backlog_guard.py --format grok", restored["hooks"]["PreToolUse"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
