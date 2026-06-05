"""Controlled dry-run/execute driver for Amara operation plans."""

from __future__ import annotations

import base64
import binascii
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from amara_local.config import ACTOR_PREFIX
from amara_local.manifest import RunManifest
from amara_local.safety import assert_plan_safe


DELETE_ASSET_TOOL = "toolset_registry.toolsets.core.asset.AssetTools.delete"
DELETE_ACTOR_TOOL = "toolset_registry.toolsets.core.scene.SceneTools.delete_actor"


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
    captured_screenshots: list[str] = []

    if execute:
        blockers.extend(_preflight_execute_blockers(plan, mcp_client))
        if not blockers:
            tool_calls, blockers = _load_recommended_toolsets(mcp_client)
        if not blockers:
            operation_tool_calls, blockers, captured_screenshots = _execute_operations(
                plan,
                mcp_client,
                trace_dir,
            )
            tool_calls.extend(operation_tool_calls)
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
        screenshots=[*(screenshots or []), *captured_screenshots],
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
        "screenshots": list(manifest.screenshots),
        "operations": list(plan.get("operations") or []),
        "tool_calls": tool_calls,
        "blockers": blockers,
        "manifest": asdict(manifest),
    }
    _write_json(report_path, report)
    return report


def build_rollback_plan(manifest: RunManifest | dict[str, Any]) -> dict[str, Any]:
    rollback = _manifest_field(manifest, "rollback", default={})
    assets = _dedupe_strings(rollback.get("assets") or [])
    actors = _dedupe_draft_actor_refs(rollback.get("new_actors") or [])
    operations = [
        *[_delete_draft_actor_operation(actor_ref) for actor_ref in actors],
        *[_delete_draft_asset_operation(path) for path in assets],
    ]
    plan = {
        "plan_type": "amara_local.rollback_plan",
        "mode": "dry_run",
        "shot_id": f"rollback:{_manifest_field(manifest, 'shot_id', default='')}",
        "writes": [
            {"path": path, "asserted_scope": True}
            for path in assets
        ],
        "operations": operations,
        "rollback": {
            "new_actors": [],
            "assets": [],
            "transform_snapshots": [],
        },
        "requires_human_review": [],
        "source_trace_id": _manifest_field(manifest, "trace_id", default=""),
    }
    assert_plan_safe(plan)
    return plan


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


def _delete_draft_asset_operation(path: str) -> dict[str, Any]:
    return {
        "kind": "delete_draft_asset",
        "tool": DELETE_ASSET_TOOL,
        "arguments": {"path": path},
        "write_path": path,
    }


def _delete_draft_actor_operation(actor_ref: str) -> dict[str, Any]:
    return {
        "kind": "delete_draft_actor",
        "tool": DELETE_ACTOR_TOOL,
        "arguments": {"actor": {"refPath": actor_ref}},
        "actor_ref": actor_ref,
    }


def _manifest_field(
    manifest: RunManifest | dict[str, Any],
    key: str,
    *,
    default: Any,
) -> Any:
    if isinstance(manifest, dict):
        return manifest.get(key, default)
    return getattr(manifest, key, default)


def _dedupe_draft_actor_refs(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = _actor_ref_path(value)
        if not text or text in seen:
            continue
        if not _is_draft_actor_ref(text):
            raise ValueError(
                f"Rollback actor must start with {ACTOR_PREFIX}: {text}"
            )
        seen.add(text)
        result.append(text)
    return result


def _actor_ref_path(value: Any) -> str:
    if isinstance(value, dict):
        ref_path = value.get("refPath")
        return ref_path if isinstance(ref_path, str) else ""
    return str(value)


def _is_draft_actor_ref(actor_ref: str) -> bool:
    actor_name = actor_ref
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name.startswith(ACTOR_PREFIX)


def _dedupe_strings(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value)
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _load_recommended_toolsets(
    mcp_client: Any,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not hasattr(mcp_client, "load_recommended_toolsets"):
        return [
            {
                "tool": "load_toolset",
                "args": {"toolset_name": "<recommended>"},
                "result": None,
                "error": "MCP client cannot load recommended toolsets",
            }
        ], ["load_toolset failed: MCP client cannot load recommended toolsets"]

    try:
        results = mcp_client.load_recommended_toolsets()
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        error = str(exc)
        return [
            {
                "tool": "load_toolset",
                "args": {"toolset_name": "<recommended>"},
                "result": None,
                "error": error,
            }
        ], [f"load_toolset failed: {error}"]

    return [
        {
            "tool": "load_toolset",
            "args": {"toolset_name": str(item.get("toolset", "<recommended>"))},
            "result": item.get("result", item),
            "error": None,
        }
        for item in results
        if isinstance(item, dict)
    ], []


def _execute_operations(
    plan: dict[str, Any],
    mcp_client: Any,
    trace_dir: Path,
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    tool_calls: list[dict[str, Any]] = []
    blockers: list[str] = []
    screenshots: list[str] = []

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

        screenshot_path: Path | None = None
        if operation.get("screenshot") is True:
            try:
                screenshot_path = _persist_screenshot_result(
                    result,
                    trace_dir=trace_dir,
                    index=len(screenshots) + 1,
                )
            except ValueError as exc:
                blockers.append(f"{tool} screenshot capture failed: {exc}")

        tool_calls.append(
            {
                "tool": tool,
                "args": arguments,
                "result": result,
                "error": None,
            }
        )

        if screenshot_path is not None:
            screenshots.append(str(screenshot_path))
        if blockers:
            break

    return tool_calls, blockers, screenshots


def _persist_screenshot_result(
    result: dict[str, Any],
    *,
    trace_dir: Path,
    index: int,
) -> Path:
    image = _extract_image_payload(result)
    if image is None:
        raise ValueError("tool result did not include an editor image")

    try:
        image_bytes = base64.b64decode(image["data"], validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("tool result included invalid base64 image data") from exc

    screenshot_dir = trace_dir / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    screenshot_path = (
        screenshot_dir / f"shot-{index:03d}.{_mime_extension(image['mimeType'])}"
    )
    screenshot_path.write_bytes(image_bytes)
    return screenshot_path


def _extract_image_payload(result: dict[str, Any]) -> dict[str, str] | None:
    if not isinstance(result, dict):
        return None

    if _is_image_payload(result):
        return result

    return_value = result.get("returnValue")
    if isinstance(return_value, dict) and _is_image_payload(return_value):
        return return_value

    content = result.get("content")
    if isinstance(content, list):
        for item in content:
            if not isinstance(item, dict) or not isinstance(item.get("text"), str):
                continue
            try:
                parsed = json.loads(item["text"])
            except json.JSONDecodeError:
                continue
            image = _extract_image_payload(parsed)
            if image is not None:
                return image

    return None


def _is_image_payload(value: dict[str, Any]) -> bool:
    return isinstance(value.get("mimeType"), str) and isinstance(
        value.get("data"), str
    )


def _mime_extension(mime_type: str) -> str:
    if mime_type == "image/png":
        return "png"
    if mime_type == "image/jpeg":
        return "jpg"
    if mime_type == "image/webp":
        return "webp"
    return "bin"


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
