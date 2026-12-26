#!/usr/bin/env python3
"""Hook PreToolUse agnostico al harness para frontend-spec (100% stdlib, fail-open)."""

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

_PATH_KEYS = ("Path", "TargetFile", "file_path", "path", "target_file")
_VALID_DECISIONS = ("allow", "deny", "ask")


def _emit_json(decision: str, reason: Optional[str] = None) -> None:
    payload = {"decision": decision}
    if decision != "allow" and reason:
        payload["reason"] = reason
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _emit_allow() -> None:
    _emit_json("allow")


def _extract_target_path(payload: dict[str, Any]) -> Optional[str]:
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return None
    args = tool_call.get("args")
    if not isinstance(args, dict):
        return None
    for key in _PATH_KEYS:
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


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
    try:
        raw_input = sys.stdin.read()
        if not raw_input or not raw_input.strip():
            _emit_allow()
            return 0

        payload = json.loads(raw_input)
        if not isinstance(payload, dict):
            _emit_allow()
            return 0

        target_path = _extract_target_path(payload)
        if not target_path:
            _emit_allow()
            return 0

        project_root = _find_project_root(payload)
        if project_root is None:
            _emit_allow()
            return 0

        cmd = _resolve_cli_command(project_root, target_path)
        if cmd is None:
            _emit_allow()
            return 0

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
            _emit_allow()
            return 0

        stdout_text = (proc.stdout or "").strip()
        if not stdout_text:
            _emit_allow()
            return 0

        result = json.loads(stdout_text)
        if not isinstance(result, dict):
            _emit_allow()
            return 0

        decision = result.get("decision")
        if decision not in _VALID_DECISIONS:
            _emit_allow()
            return 0

        reason = result.get("reason")
        if isinstance(reason, str) and reason.strip():
            _emit_json(decision, reason.strip())
        else:
            _emit_json(decision)
        return 0
    except Exception:
        _emit_allow()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
