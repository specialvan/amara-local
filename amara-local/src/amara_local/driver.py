"""Controlled dry-run/execute driver for Amara operation plans."""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from amara_local.backends.types import ToolSafetyClass, classify_tool
from amara_local.config import ACTOR_PREFIX
from amara_local.manifest import RunManifest
from amara_local.safety import assert_not_protected, assert_plan_safe, assert_write_scope


DELETE_ASSET_TOOL = "toolset_registry.toolsets.core.asset.AssetTools.delete"
DELETE_ACTOR_TOOL = "toolset_registry.toolsets.core.scene.SceneTools.delete_actor"


def run_operation_plan(
    plan: dict[str, Any],
    output_root: str | Path,
    trace_id: str,
    execute: bool = False,
    mcp_client: Any = None,
    screenshots: list[str] | None = None,
    backend_preview: dict[str, Any] | None = None,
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
    approval_request: dict[str, Any] | None = None
    approval_request_path: Path | None = None
    approval_request_markdown_path: Path | None = None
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
            approval_request = _dangerous_tool_approval_request(
                plan=plan,
                trace_id=trace_id,
                blockers=blockers,
            )
            if approval_request is not None:
                approval_request_path = _write_approval_request_json(
                    trace_dir=trace_dir,
                    approval_request=approval_request,
                )
                approval_request_markdown_path = _write_approval_request_markdown(
                    trace_dir=trace_dir,
                    approval_request=approval_request,
                )
            blocker_path = _write_blocker_report(
                root=root,
                trace_id=trace_id,
                blockers=blockers,
                tool_calls=tool_calls,
                approval_request_path=approval_request_path,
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
    if backend_preview is not None:
        report["backend_preview"] = backend_preview
    if approval_request is not None:
        report["approval_request"] = approval_request
        report["approval_request_path"] = str(approval_request_path)
        report["approval_request_markdown_path"] = str(
            approval_request_markdown_path
        )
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
        tool = operation.get("tool")
        arguments = operation.get("arguments")
        operation_name = operation.get("kind", "<unknown>")
        if not tool or not isinstance(arguments, dict):
            blockers.append(
                f"Operation '{operation_name}' has no MCP tool binding"
            )
            continue

        safety_class = classify_tool(str(tool))
        if safety_class == ToolSafetyClass.UNKNOWN:
            blockers.append(
                f"Operation '{operation_name}' uses unknown safety class for tool "
                f"'{tool}'"
            )
        elif safety_class == ToolSafetyClass.ESCAPE_HATCH:
            blockers.append(
                f"Operation '{operation_name}' uses escape_hatch tool '{tool}' "
                "and cannot execute automatically"
            )
        elif safety_class == ToolSafetyClass.DESTRUCTIVE and not (
            _is_controlled_rollback_delete(plan, operation)
        ):
            blockers.append(
                f"Operation '{operation_name}' uses destructive tool '{tool}' "
                "and cannot execute automatically"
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


def _is_controlled_rollback_delete(
    plan: dict[str, Any],
    operation: dict[str, Any],
) -> bool:
    if plan.get("plan_type") != "amara_local.rollback_plan":
        return False

    if operation.get("kind") == "delete_draft_asset":
        write_path = operation.get("write_path")
        if not isinstance(write_path, str):
            return False
        try:
            assert_not_protected(write_path)
            assert_write_scope(write_path)
        except ValueError:
            return False
        return True

    if operation.get("kind") == "delete_draft_actor":
        actor_ref = _actor_ref_path(operation.get("actor_ref"))
        return bool(actor_ref and _is_draft_actor_ref(actor_ref))

    return False


def _dangerous_tool_approval_request(
    *,
    plan: dict[str, Any],
    trace_id: str,
    blockers: list[str],
) -> dict[str, Any] | None:
    blocked_operations = _dangerous_blocked_operations(plan)
    if not blocked_operations:
        return None

    plan_hash = _stable_hash(plan)
    signable_payload = {
        "trace_id": trace_id,
        "shot_id": str(plan.get("shot_id", "")),
        "plan_hash": plan_hash,
        "blocked_operations": blocked_operations,
        "blockers": blockers,
    }
    signable_payload_hash = _stable_hash(signable_payload)
    request_suffix = signable_payload_hash.removeprefix("sha256:")[:12]
    return {
        "request_type": "amara_local.dangerous_tool_approval_request",
        "request_id": f"dangerous-tool:{trace_id}:{request_suffix}",
        "trace_id": trace_id,
        "shot_id": str(plan.get("shot_id", "")),
        "status": "pending_human_review",
        "execution_policy": "automatic_execute_blocked",
        "plan_hash": plan_hash,
        "blocked_operations": blocked_operations,
        "blockers": list(blockers),
        "required_review": _dedupe_strings(
            [
                *list(plan.get("requires_human_review") or []),
                "dangerous_tool_approval",
            ]
        ),
        "signature": {
            "status": "unsigned",
            "required_reviewer": "human_reviewer",
            "signable_payload_hash": signable_payload_hash,
        },
    }


def _dangerous_blocked_operations(plan: dict[str, Any]) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []
    for index, operation in enumerate(plan.get("operations") or []):
        if not isinstance(operation, dict) or not operation.get("tool"):
            continue
        safety_class = classify_tool(str(operation["tool"]))
        if safety_class == ToolSafetyClass.ESCAPE_HATCH:
            operations.append(
                _approval_operation(index, operation, safety_class)
            )
        elif safety_class == ToolSafetyClass.DESTRUCTIVE and not (
            _is_controlled_rollback_delete(plan, operation)
        ):
            operations.append(
                _approval_operation(index, operation, safety_class)
            )
    return operations


def _approval_operation(
    index: int,
    operation: dict[str, Any],
    safety_class: ToolSafetyClass,
) -> dict[str, Any]:
    approval_operation = {
        "index": index,
        "kind": str(operation.get("kind", "<unknown>")),
        "tool": str(operation["tool"]),
        "safety_class": safety_class.value,
        "arguments_hash": _stable_hash(operation.get("arguments") or {}),
        "operation_hash": _stable_hash(operation),
    }
    for key in ("write_path", "actor_ref"):
        if operation.get(key):
            approval_operation[key] = str(operation[key])
    return approval_operation


def _stable_hash(payload: Any) -> str:
    normalized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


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
    approval_request_path: Path | None = None,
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
    if approval_request_path is not None:
        lines.extend(
            [
                "## Approval Request",
                "",
                (
                    "A dangerous-tool approval request was generated, but "
                    "automatic execute remains blocked."
                ),
                "",
                f"- {approval_request_path}",
                "",
            ]
        )
    blocker_path.write_text("\n".join(lines), encoding="utf-8")
    return blocker_path


def _write_approval_request_json(
    *,
    trace_dir: Path,
    approval_request: dict[str, Any],
) -> Path:
    approval_path = trace_dir / "approval_request.json"
    _write_json(approval_path, approval_request)
    return approval_path


def _write_approval_request_markdown(
    *,
    trace_dir: Path,
    approval_request: dict[str, Any],
) -> Path:
    markdown_path = trace_dir / "approval_request.md"
    lines = [
        f"# Dangerous Tool Approval Request {approval_request['trace_id']}",
        "",
        "automatic execute remains blocked until a separate signed human review exists.",
        "",
        f"- Request ID: {approval_request['request_id']}",
        f"- Status: {approval_request['status']}",
        f"- Shot ID: {approval_request['shot_id']}",
        f"- Plan hash: {approval_request['plan_hash']}",
        "- Required review: " + ", ".join(approval_request["required_review"]),
        (
            "- Required reviewer: "
            f"{approval_request['signature']['required_reviewer']}"
        ),
        (
            "- Signable payload hash: "
            f"{approval_request['signature']['signable_payload_hash']}"
        ),
        "",
        "## Blocked Operations",
        "",
        "| Index | Kind | Safety | Tool | Arguments Hash |",
        "| --- | --- | --- | --- | --- |",
    ]
    for operation in approval_request["blocked_operations"]:
        lines.append(
            "| {index} | {kind} | {safety} | {tool} | {arguments_hash} |".format(
                index=operation["index"],
                kind=operation["kind"],
                safety=operation["safety_class"],
                tool=operation["tool"],
                arguments_hash=operation["arguments_hash"],
            )
        )
    lines.extend(
        [
            "",
            "## Blockers",
            "",
            *[f"- {blocker}" for blocker in approval_request["blockers"]],
            "",
        ]
    )
    markdown_path.write_text("\n".join(lines), encoding="utf-8")
    return markdown_path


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
