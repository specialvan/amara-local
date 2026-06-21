"""UE5.8 editor launch helpers for live MCP execution."""

from __future__ import annotations

from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
import subprocess
import time
from typing import Any
import urllib.parse

from amara_local.config import MCP_URL
from amara_local.mcp_client import MCPClient


DEFAULT_UE58_ROOT = r"G:\SteamLibrary\UE_5.8"
# Primary VP project for UE 5.8 native Fab assets (Dark Knight + MW Landscape).
# Set 2026-06-21 when the user opened a fresh UE 5.8 project with native-5.8
# Fab content; this replaces the older UE58McpProbe project as the default
# MCP target. The legacy project is retained as a 5.6 fallback per
# docs/opus-research/2026-06-21-handoff-ue58-fab-pivot.md.
DEFAULT_UE58_PROJECT_RELATIVE = Path(
    "ueproject5.6/UE5_8_TSET/UE5_8_TSET.uproject"
)
DEFAULT_UE58_UPROJECT = (
    r"E:\ueproject5.6\UE5_8_TSET\UE5_8_TSET.uproject"
)
DEFAULT_UE58_FALLBACK_UPROJECT = (
    r"D:\workspace\ue5-niagara\amara-research"
    r"\UE58McpProbe\UE58McpProbe.uproject"
)
DEFAULT_UE_START_TIMEOUT_SECONDS = 300.0
DEFAULT_MCP_PATH = "/mcp"


class UELaunchError(RuntimeError):
    """Raised when UE cannot be started or its MCP endpoint never becomes ready."""


def ensure_ue_mcp_running(
    *,
    mcp_url: str = MCP_URL,
    ue_root: str | Path = "",
    uproject: str | Path = "",
    timeout_seconds: float = DEFAULT_UE_START_TIMEOUT_SECONDS,
    probe_func: Any | None = None,
    launch_func: Any | None = None,
    port_owner_func: Any | None = None,
    sleep_func: Any | None = None,
    monotonic_func: Any | None = None,
) -> dict[str, Any]:
    """Start UE5.8 with MCP enabled when the target MCP endpoint is unavailable."""

    probe = probe_func or probe_mcp_ready
    launch = launch_func or launch_unreal_editor
    port_owner = port_owner_func or find_mcp_port_owner
    sleep = sleep_func or time.sleep
    monotonic = monotonic_func or time.monotonic

    started_at = datetime.now(UTC).isoformat()
    port = mcp_port_from_url(mcp_url)
    _assert_supported_mcp_path(mcp_url)

    base = {
        "enabled": True,
        "mcp_url": mcp_url,
        "mcp_port": port,
        "started_at": started_at,
    }
    if probe(mcp_url):
        result = {
            **base,
            "status": "already_running",
            "started": False,
            "ready": True,
            "wait_seconds": 0.0,
        }
        _attach_port_owner(result, port_owner, mcp_url)
        return result

    editor_path = resolve_unreal_editor(ue_root)
    project_path = resolve_uproject(uproject)
    command = unreal_editor_command(editor_path, project_path, port)

    start_time = monotonic()
    process = launch(command=command, cwd=editor_path.parent)
    pid = getattr(process, "pid", None)
    deadline = start_time + max(0.0, float(timeout_seconds))

    while True:
        if probe(mcp_url):
            result = {
                **base,
                "status": "started",
                "started": True,
                "ready": True,
                "pid": pid,
                "ue_root": str(resolve_ue_root(ue_root)),
                "editor_path": str(editor_path),
                "uproject": str(project_path),
                "command": [str(item) for item in command],
                "wait_seconds": round(monotonic() - start_time, 3),
            }
            _attach_port_owner(result, port_owner, mcp_url)
            return result

        exit_code = _poll_process(process)
        if exit_code is not None:
            raise UELaunchError(
                "UnrealEditor exited before the UE5.8 MCP endpoint became ready "
                f"at {mcp_url} (exit_code={exit_code})."
            )

        now = monotonic()
        if now >= deadline:
            raise UELaunchError(
                "Timed out waiting for the UE5.8 MCP endpoint at "
                f"{mcp_url} after {timeout_seconds:g}s. "
                f"Started editor pid={pid} project={project_path}."
            )
        sleep(min(2.0, max(0.0, deadline - now)))


def probe_mcp_ready(mcp_url: str) -> bool:
    """Return True when a JSON-RPC initialize handshake succeeds."""

    try:
        client = MCPClient(mcp_url)
        client.initialize()
        client.send_initialized()
    except Exception:
        return False
    return True


def launch_unreal_editor(
    *,
    command: list[str],
    cwd: str | Path,
) -> subprocess.Popen[Any]:
    kwargs: dict[str, Any] = {
        "cwd": str(cwd),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(command, **kwargs)


def find_mcp_port_owner(
    mcp_url: str,
    *,
    run_func: Any | None = None,
) -> dict[str, Any]:
    """Return best-effort local process metadata for the MCP TCP listener."""

    port = mcp_port_from_url(mcp_url)
    if run_func is None and os.name != "nt":
        return {}
    return _windows_tcp_port_owner(port, run_func=run_func)


def unreal_editor_command(
    editor_path: Path,
    uproject_path: Path,
    port: int,
) -> list[str]:
    return [
        str(editor_path),
        str(uproject_path),
        "-ModelContextProtocolStartServer",
        f"-ModelContextProtocolPort={port}",
    ]


def _attach_port_owner(
    result: dict[str, Any],
    port_owner_func: Any,
    mcp_url: str,
) -> None:
    try:
        owner = port_owner_func(mcp_url)
    except Exception as exc:  # noqa: BLE001 - owner metadata must not block launch.
        result["port_owner"] = {
            "status": "unavailable",
            "error": str(exc),
        }
        return
    if owner:
        result["port_owner"] = owner


def _windows_tcp_port_owner(
    port: int,
    *,
    run_func: Any | None = None,
) -> dict[str, Any]:
    runner = run_func or _run_text_command
    netstat_output = runner(["netstat", "-ano", "-p", "TCP"])
    listener = _parse_netstat_tcp_listener(netstat_output, port)
    if not listener:
        return {}

    pid = listener.get("pid")
    process = _windows_process_info(int(pid), run_func=runner) if pid else {}
    return {
        **listener,
        **process,
    }


def _parse_netstat_tcp_listener(output: str, port: int) -> dict[str, Any]:
    line_pattern = re.compile(
        r"^\s*TCP\s+(?P<local>\S+)\s+(?P<remote>\S+)\s+"
        r"(?P<state>\S+)\s+(?P<pid>\d+)\s*$",
        re.IGNORECASE,
    )
    for line in output.splitlines():
        match = line_pattern.match(line)
        if not match:
            continue
        state = match.group("state").upper()
        local_address, local_port = _split_netstat_address(match.group("local"))
        if state == "LISTENING" and local_port == port:
            return {
                "pid": int(match.group("pid")),
                "local_address": local_address,
                "local_port": local_port,
                "state": state,
            }
    return {}


def _split_netstat_address(value: str) -> tuple[str, int | None]:
    address, separator, port_text = value.rpartition(":")
    if not separator:
        return value.strip("[]"), None
    try:
        port = int(port_text)
    except ValueError:
        port = None
    return address.strip("[]"), port


def _windows_process_info(
    pid: int,
    *,
    run_func: Any,
) -> dict[str, Any]:
    script = (
        "$p = Get-CimInstance Win32_Process "
        f"-Filter 'ProcessId = {pid}' | "
        "Select-Object -First 1 ProcessId,Name,CommandLine; "
        "if ($null -ne $p) { $p | ConvertTo-Json -Compress }"
    )
    try:
        output = run_func(["powershell", "-NoProfile", "-Command", script])
        data = json.loads(output) if output.strip() else {}
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    process_name = data.get("Name")
    command_line = data.get("CommandLine")
    result: dict[str, Any] = {}
    if isinstance(process_name, str) and process_name:
        result["process_name"] = process_name
    if isinstance(command_line, str) and command_line:
        result["command_line"] = command_line
    return result


def _run_text_command(command: list[str]) -> str:
    completed = subprocess.run(
        command,
        capture_output=True,
        check=False,
        text=True,
        timeout=5,
    )
    if completed.returncode != 0:
        raise UELaunchError(
            f"Command failed while probing MCP port owner: {' '.join(command)}"
        )
    return completed.stdout


def resolve_unreal_editor(ue_root: str | Path = "") -> Path:
    root = resolve_ue_root(ue_root)
    candidates = [
        root / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe",
        root / "Engine" / "Binaries" / "Linux" / "UnrealEditor",
        root / "Engine" / "Binaries" / "Mac" / "UnrealEditor.app",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise UELaunchError(
        "UnrealEditor binary was not found under UE root "
        f"{root}. Expected {candidates[0]}."
    )


def resolve_ue_root(ue_root: str | Path = "") -> Path:
    value = str(ue_root or os.environ.get("AMARA_UE58_ROOT") or DEFAULT_UE58_ROOT)
    root = Path(value)
    if not root.exists():
        raise UELaunchError(f"UE5.8 root does not exist: {root}")
    if not root.is_dir():
        raise UELaunchError(f"UE5.8 root is not a directory: {root}")
    return root


def resolve_uproject(uproject: str | Path = "") -> Path:
    if str(uproject or "").strip():
        project = Path(uproject)
        if project.exists():
            return project
        raise UELaunchError(f"UE project does not exist: {project}")

    candidates = _default_uproject_candidates()
    for candidate in candidates:
        if candidate.exists():
            return candidate
    candidate_text = ", ".join(str(candidate) for candidate in candidates)
    raise UELaunchError(
        "No UE5.8 MCP probe project was found. Pass --uproject or set "
        f"AMARA_UE58_UPROJECT. Checked: {candidate_text}"
    )


def mcp_port_from_url(mcp_url: str) -> int:
    parsed = urllib.parse.urlparse(mcp_url)
    if parsed.scheme == "http":
        return parsed.port or 80
    if parsed.scheme == "https":
        return parsed.port or 443
    raise UELaunchError(f"Unsupported MCP URL scheme for UE auto-start: {mcp_url}")


def _assert_supported_mcp_path(mcp_url: str) -> None:
    parsed = urllib.parse.urlparse(mcp_url)
    path = parsed.path or DEFAULT_MCP_PATH
    if path != DEFAULT_MCP_PATH:
        raise UELaunchError(
            "UE5.8 MCP auto-start supports the default /mcp path only because "
            "the UE command line exposes a port override but no URL path override. "
            f"Received: {mcp_url}"
        )


def _default_uproject_candidates() -> list[Path]:
    candidates: list[Path] = []
    env_project = os.environ.get("AMARA_UE58_UPROJECT")
    if env_project:
        candidates.append(Path(env_project))

    cwd = Path.cwd()
    candidates.extend(
        [
            cwd / "UE5_8_TSET.uproject",
            cwd.parent / DEFAULT_UE58_PROJECT_RELATIVE,
            Path(DEFAULT_UE58_UPROJECT),
            Path(DEFAULT_UE58_FALLBACK_UPROJECT),
            cwd / "UE58McpProbe.uproject",
        ]
    )

    result: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        result.append(candidate)
    return result


def _poll_process(process: Any) -> int | None:
    poll = getattr(process, "poll", None)
    if not callable(poll):
        return None
    return poll()
