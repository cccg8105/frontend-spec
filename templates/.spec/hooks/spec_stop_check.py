#!/usr/bin/env python3
"""Hook Stop multi-harness para frontend-spec (100% stdlib, fail-open)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, List, Optional

for _stream_name in ("stdin", "stdout", "stderr"):
    _stream = getattr(sys, _stream_name, None)
    if _stream is not None and hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

_VALID_FORMATS = ("antigravity", "claude", "cursor", "grok")
_FALSY_VALUES = ("false", "off", "no", "0")
_MAX_SUMMARY_CHARS = 1200


def _parse_format(argv: List[str]) -> str:
    """Extrae --format sin abortar con codigo 2 (reservado para bloqueo en Grok)."""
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


def _emit_ok() -> int:
    sys.stdout.write("{}\n")
    sys.stdout.flush()
    return 0


def _emit_failure(fmt: str, summary: str) -> int:
    message = summary.strip() or "frontend-spec Stop check detecto errores en las especificaciones."
    if fmt == "claude":
        sys.stdout.write(
            json.dumps({"decision": "block", "reason": message}, ensure_ascii=False) + "\n"
        )
        sys.stdout.flush()
        return 0
    if fmt == "cursor":
        sys.stdout.write(
            json.dumps({"followup_message": message}, ensure_ascii=False) + "\n"
        )
        sys.stdout.flush()
        return 0
    if fmt == "grok":
        sys.stderr.write(message + "\n")
        sys.stderr.flush()
        return 2
    # antigravity (default)
    sys.stdout.write(
        json.dumps({"decision": "continue", "reason": message}, ensure_ascii=False) + "\n"
    )
    sys.stdout.flush()
    return 0


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if isinstance(value, bool):
            return int(value)
        return int(value)
    except (TypeError, ValueError):
        return default


def _is_loop_guarded(fmt: str, event: dict[str, Any]) -> bool:
    if fmt == "antigravity":
        if event.get("continuationActive") is True:
            return True
        termination_reason = event.get("terminationReason")
        if termination_reason not in (None, "", "NO_TOOL_CALL"):
            return True
        return False

    if fmt in ("claude", "grok"):
        if event.get("stop_hook_active") is True:
            return True
        if event.get("continuationActive") is True:
            return True
        return False

    if fmt == "cursor":
        status = str(event.get("status") or "").strip().lower()
        if status in ("aborted", "error"):
            return True
        if _safe_int(event.get("loop_count"), 0) >= 1:
            return True
        if event.get("stop_hook_active") is True:
            return True
        return False

    return False


def _find_project_root(event: dict[str, Any]) -> Optional[Path]:
    candidates: List[str] = []
    cwd = event.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(cwd.strip())

    ws_paths = event.get("workspacePaths")
    if isinstance(ws_paths, list) and ws_paths:
        first_ws = ws_paths[0]
        if isinstance(first_ws, str) and first_ws.strip():
            candidates.append(first_ws.strip())

    env_project_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if isinstance(env_project_dir, str) and env_project_dir.strip():
        candidates.append(env_project_dir.strip())

    try:
        candidates.append(os.getcwd())
    except OSError:
        pass

    for raw_start in candidates:
        start = Path(raw_start)
        if not start.exists():
            continue
        base = start if start.is_dir() else start.parent
        for directory in (base, *base.parents):
            if (directory / ".spec" / "config.yaml").is_file():
                return directory.resolve()
    return None


def _is_stop_check_enabled(config_path: Path) -> bool:
    try:
        text = config_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False

    in_hooks_section = False
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" \t"))
        if indent == 0:
            if re.match(r"^hooks:\s*(?:#.*)?$", stripped):
                in_hooks_section = True
            else:
                in_hooks_section = False
            continue
        if in_hooks_section:
            m = re.match(r"^stop_check_enabled:\s*(.*)$", stripped)
            if m:
                val = m.group(1).split("#", 1)[0].strip().strip("\"'").lower()
                if val in _FALSY_VALUES:
                    return False
                return True
    return True


def _resolve_cli_command(project_root: Path) -> Optional[List[str]]:
    for bin_name in ("frontend-spec", "fspec"):
        resolved = shutil.which(bin_name)
        if resolved:
            return [resolved, "check", "--dir", str(project_root)]

    local_main = project_root / "cli" / "main.py"
    if local_main.is_file():
        return [
            sys.executable,
            "-B",
            str(local_main),
            "check",
            "--dir",
            str(project_root),
        ]
    return None


def _build_error_summary(project_root: Path, stdout_text: str, stderr_text: str) -> str:
    parts = [p.strip() for p in (stdout_text, stderr_text) if p and p.strip()]
    combined = "\n".join(parts)
    if len(combined) > _MAX_SUMMARY_CHARS:
        combined = "..." + combined[-(_MAX_SUMMARY_CHARS - 3) :]
    header = (
        f"frontend-spec Stop check fallo (`fspec check --dir {project_root}`). "
        "Corrige los errores antes de cerrar el turno:"
    )
    if combined:
        return f"{header}\n{combined}"
    return header


def main() -> int:
    fmt = _parse_format(sys.argv[1:])
    try:
        raw_input = sys.stdin.read()
        if not raw_input or not raw_input.strip():
            return _emit_ok()

        event = json.loads(raw_input)
        if not isinstance(event, dict):
            return _emit_ok()

        if _is_loop_guarded(fmt, event):
            return _emit_ok()

        project_root = _find_project_root(event)
        if project_root is None:
            return _emit_ok()

        config_path = project_root / ".spec" / "config.yaml"
        if not config_path.is_file():
            return _emit_ok()

        if not _is_stop_check_enabled(config_path):
            return _emit_ok()

        cmd = _resolve_cli_command(project_root)
        if cmd is None:
            return _emit_ok()

        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            cmd,
            cwd=str(project_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=12,
            env=env,
        )
        if proc.returncode == 0:
            return _emit_ok()

        summary = _build_error_summary(project_root, proc.stdout or "", proc.stderr or "")
        return _emit_failure(fmt, summary)
    except Exception:
        return _emit_ok()


if __name__ == "__main__":
    raise SystemExit(main())
