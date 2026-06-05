"""Controlled dry-run/execute driver for Amara operation plans."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from amara_local.manifest import RunManifest
from amara_local.safety import assert_plan_safe


def run_operation_plan(
    plan: dict[str, Any],
    output_root: str | Path,
    trace_id: str,
    execute: bool = False,
    mcp_client: Any = None,
    screenshots: list[str] | None = None,
) -> dict[str, Any]:
    assert_plan_safe(plan)

    root = Path(output_root)
    trace_dir = root / trace_id
    trace_dir.mkdir(parents=True, exist_ok=True)
    plan_path = trace_dir / "plan.json"
    report_path = trace_dir / "report.json"
    manifest_path = trace_dir / "manifest.json"

    _write_json(plan_path, plan)

    mode = "execute" if execute else "dry_run"
    tool_calls: list[dict[str, Any]] = []
    blockers: list[str] = []
    blocker_path: Path | None = None

    if execute:
        blockers.extend(_preflight_execute_blockers(plan, mcp_client))
        if not blockers:
            tool_calls, blockers = _execute_operations(plan, mcp_client)
        if blockers:
            blocker_path = _write_blocker_report(
                root=root,
                trace_id=trace_id,
                blockers=blockers,
                tool_calls=tool_calls,
            )

    manifest = RunManifest(
        trace_id=trace_id,
        mode=mode,
        shot_id=str(plan.get("shot_id", "")),
        plan_path=str(plan_path),
        tool_calls=tool_calls,
        writes=list(plan.get("writes") or []),
        screenshots=screenshots or [],
        rollback=dict(plan.get("rollback") or {}),
        blockers=blockers,
        human_review=list(plan.get("requires_human_review") or []),
    )
    manifest.to_json(manifest_path)

    report = {
        "trace_id": trace_id,
        "status": _status(execute=execute, blockers=blockers),
        "execute": execute,
        "plan_path": str(plan_path),
        "manifest_path": str(manifest_path),
        "blocker_path": str(blocker_path) if blocker_path is not None else None,
        "planned_writes": list(plan.get("writes") or []),
        "operations": list(plan.get("operations") or []),
        "tool_calls": tool_calls,
        "blockers": blockers,
        "manifest": asdict(manifest),
    }
    _write_json(report_path, report)
    return report


def _preflight_execute_blockers(
    plan: dict[str, Any],
    mcp_client: Any,
) -> list[str]:
    blockers: list[str] = []
    if mcp_client is None:
        blockers.append("MCP client is required for execute")

    for operation in plan.get("operations") or []:
        if not operation.get("tool") or not isinstance(
            operation.get("arguments"), dict
        ):
            blockers.append(
                f"Operation '{operation.get('kind', '<unknown>')}' has no MCP tool binding"
            )
    return blockers


def _execute_operations(
    plan: dict[str, Any],
    mcp_client: Any,
) -> tuple[list[dict[str, Any]], list[str]]:
    tool_calls: list[dict[str, Any]] = []
    blockers: list[str] = []

    for operation in plan.get("operations") or []:
        tool = operation["tool"]
        arguments = operation["arguments"]
        try:
            result = mcp_client.call_tool(tool, arguments)
        except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
            error = str(exc)
            tool_calls.append(
                {
                    "tool": tool,
                    "args": arguments,
                    "result": None,
                    "error": error,
                }
            )
            blockers.append(f"{tool} failed: {error}")
            break

        tool_calls.append(
            {
                "tool": tool,
                "args": arguments,
                "result": result,
                "error": None,
            }
        )

    return tool_calls, blockers


def _write_blocker_report(
    root: Path,
    trace_id: str,
    blockers: list[str],
    tool_calls: list[dict[str, Any]],
) -> Path:
    blocker_dir = root / "blockers"
    blocker_dir.mkdir(parents=True, exist_ok=True)
    blocker_path = blocker_dir / f"{trace_id}.md"
    lines = [
        f"# Amara Blocker {trace_id}",
        "",
        "## Blockers",
        *[f"- {blocker}" for blocker in blockers],
        "",
        "## Tool Calls",
        "```json",
        json.dumps(tool_calls, ensure_ascii=False, indent=2),
        "```",
        "",
    ]
    blocker_path.write_text("\n".join(lines), encoding="utf-8")
    return blocker_path


def _status(execute: bool, blockers: list[str]) -> str:
    if blockers:
        return "blocked"
    return "executed" if execute else "dry_run"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
