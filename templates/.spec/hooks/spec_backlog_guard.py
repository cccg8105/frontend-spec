#!/usr/bin/env python3
"""Hook PreToolUse multi-harness para frontend-spec (100% stdlib, fail-open)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, List, Optional

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

_PATH_KEYS = ("Path", "TargetFile", "file_path", "path", "target_file")
_VALID_DECISIONS = ("allow", "deny", "ask")
_VALID_FORMATS = ("antigravity", "claude", "cursor", "grok")


def _parse_format(argv: List[str]) -> str:
    """Extrae --format sin abortar con codigo 2 (reservado para deny en Grok)."""
    fmt = "antigravity"
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--format" and i + 1 < len(argv):
            candidate = argv[i + 1].strip().lower()
            if candidate in _VALID_FORMATS:
                fmt = candidate
            i += 2
            continue
        if arg.startswith("--format="):
            candidate = arg.split("=", 1)[1].strip().lower()
            if candidate in _VALID_FORMATS:
                fmt = candidate
        i += 1
    return fmt


def _emit_response(fmt: str, decision: str, reason: Optional[str] = None) -> int:
    reason_text = reason.strip() if isinstance(reason, str) else ""

    if fmt == "claude":
        if decision == "allow":
            sys.stdout.write("{}\n")
        else:
            payload = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason_text,
                }
            }
            sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        sys.stdout.flush()
        return 0

    if fmt == "cursor":
        if decision == "allow":
            payload = {"permission": "allow"}
        else:
            payload = {
                "permission": decision,
                "user_message": reason_text,
                "agent_message": reason_text,
            }
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        sys.stdout.flush()
        return 0

    if fmt == "grok":
        if decision == "deny":
            msg = reason_text or "Edicion bloqueada por frontend-spec PreToolUse guard."
            sys.stderr.write(msg + "\n")
            sys.stderr.flush()
            return 2
        payload = {"decision": decision}
        if decision == "ask" and reason_text:
            payload["reason"] = reason_text
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        sys.stdout.flush()
        return 0

    # antigravity (default)
    payload = {"decision": decision}
    if decision != "allow" and reason_text:
        payload["reason"] = reason_text
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    return 0


def _emit_allow(fmt: str) -> int:
    return _emit_response(fmt, "allow")


def _extract_path_from_mapping(mapping: Any) -> Optional[str]:
    if not isinstance(mapping, dict):
        return None
    for key in _PATH_KEYS:
        val = mapping.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _extract_target_path(payload: dict[str, Any]) -> Optional[str]:
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        found = _extract_path_from_mapping(tool_call.get("args"))
        if found:
            return found

    return _extract_path_from_mapping(payload.get("tool_input"))


def _find_project_root(payload: dict[str, Any]) -> Optional[Path]:
    candidates: List[str] = []
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(cwd.strip())

    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list) and ws_paths:
        first_ws = ws_paths[0]
        if isinstance(first_ws, str) and first_ws.strip():
            candidates.append(first_ws.strip())

    env_project_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if isinstance(env_project_dir, str) and env_project_dir.strip():
        candidates.append(env_project_dir.strip())

    for raw_start in candidates:
        start = Path(raw_start)
        if not start.exists():
            continue
        base = start if start.is_dir() else start.parent
        for directory in (base, *base.parents):
            if (directory / ".spec" / "config.yaml").is_file() or (
                directory / "docs" / "backlog" / "pending.md"
            ).is_file():
                return directory.resolve()
    return None


def _resolve_cli_command(project_root: Path, target_path: str) -> Optional[List[str]]:
    for bin_name in ("frontend-spec", "fspec"):
        resolved = shutil.which(bin_name)
        if resolved:
            return [
                resolved,
                "check",
                "--dir",
                str(project_root),
                "--guard-path",
                target_path,
            ]

    local_main = project_root / "cli" / "main.py"
    if local_main.is_file():
        return [
            sys.executable,
            "-B",
            str(local_main),
            "check",
            "--dir",
            str(project_root),
            "--guard-path",
            target_path,
        ]
    return None


def main() -> int:
    fmt = _parse_format(sys.argv[1:])
    try:
        raw_input = sys.stdin.read()
        if not raw_input or not raw_input.strip():
            return _emit_allow(fmt)

        payload = json.loads(raw_input)
        if not isinstance(payload, dict):
            return _emit_allow(fmt)

        target_path = _extract_target_path(payload)
        if not target_path:
            return _emit_allow(fmt)

        project_root = _find_project_root(payload)
        if project_root is None:
            return _emit_allow(fmt)

        cmd = _resolve_cli_command(project_root, target_path)
        if cmd is None:
            return _emit_allow(fmt)

        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            cmd,
            cwd=str(project_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
            env=env,
        )
        if proc.returncode != 0:
            return _emit_allow(fmt)

        stdout_text = (proc.stdout or "").strip()
        if not stdout_text:
            return _emit_allow(fmt)

        result = json.loads(stdout_text)
        if not isinstance(result, dict):
            return _emit_allow(fmt)

        decision = result.get("decision")
        if decision not in _VALID_DECISIONS:
            return _emit_allow(fmt)

        reason = result.get("reason")
        if isinstance(reason, str) and reason.strip():
            return _emit_response(fmt, decision, reason.strip())
        return _emit_response(fmt, decision)
    except Exception:
        return _emit_allow(fmt)


if __name__ == "__main__":
    raise SystemExit(main())
