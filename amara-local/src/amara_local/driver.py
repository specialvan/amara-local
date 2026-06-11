"""Controlled dry-run/execute driver for Amara operation plans."""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from amara_local.assets.primitives import asset_primitive_execute_blockers
from amara_local.backends.types import ToolSafetyClass, classify_tool
from amara_local.config import ACTOR_PREFIX, WRITE_SCOPE
from amara_local.manifest import RunManifest
from amara_local.mcp_client import (
    assert_programmatic_toolset_payload_is_strict_dict_compatible,
    pcg_json_params_policy_errors,
    scene_iteration_programmatic_operation_policy_errors,
)
from amara_local.safety import assert_not_protected, assert_plan_safe, assert_write_scope


DELETE_ASSET_TOOL = "toolset_registry.toolsets.core.asset.AssetTools.delete"
DELETE_ACTOR_TOOL = "toolset_registry.toolsets.core.scene.SceneTools.delete_actor"
PROGRAMMATIC_EXECUTE_TOOL = "ProgrammaticToolset.ProgrammaticToolset.Execute"
PROGRAMMATIC_SCENE_ITERATION_REVIEW = "programmatic_scene_iteration_review"
PCG_SPAWN_GRAPH_TOOL = "PCGToolset.PCGToolset.SpawnGraphInstance"
PCG_EXECUTE_GRAPH_TOOL = "PCGToolset.PCGToolset.ExecuteGraphInstance"
JSON_SCHEMA_TYPES = {
    "array",
    "boolean",
    "integer",
    "null",
    "number",
    "object",
    "string",
}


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
    mcp_tool_preflight = _mcp_tool_preflight_skipped(
        plan,
        reason="dry_run does not query live MCP tools/list",
    )

    if execute:
        mcp_tool_preflight = _mcp_tool_preflight_skipped(
            plan,
            reason="execute blocked before tools/list preflight",
        )
        blockers.extend(_preflight_execute_blockers(plan, mcp_client))
        if not blockers:
            tool_calls, blockers = _load_recommended_toolsets(mcp_client)
        if not blockers:
            mcp_tool_preflight, tool_preflight_blockers = (
                _preflight_available_tools(plan, mcp_client)
            )
            blockers.extend(tool_preflight_blockers)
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
        rollback=_plan_rollback(plan),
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
        "mcp_tool_preflight": mcp_tool_preflight,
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
    scene_iteration_blockers = _scene_iteration_execute_blockers(plan)
    blockers.extend(scene_iteration_blockers)
    blockers.extend(asset_primitive_execute_blockers(plan.get("asset_primitives") or []))
    if scene_iteration_blockers:
        return blockers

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


def _scene_iteration_execute_blockers(plan: dict[str, Any]) -> list[str]:
    if "scene_iteration" not in plan:
        return []
    scene_iteration = plan.get("scene_iteration")
    if not isinstance(scene_iteration, dict):
        return ["scene_iteration field must be a dict"]
    raw_operations = plan.get("operations")
    if "operations" in plan and not isinstance(raw_operations, list):
        return ["scene_iteration operations field must be a list"]
    operations = raw_operations or []
    operation_kinds = {
        str(operation.get("kind"))
        for operation in operations
        if isinstance(operation, dict) and operation.get("kind")
    }
    blockers: list[str] = []
    if "programmatic_batch" not in scene_iteration and "pcg" not in scene_iteration:
        blockers.append("scene_iteration must include programmatic_batch or pcg")
    if (
        "include_standard_chain" in scene_iteration
        and not isinstance(scene_iteration.get("include_standard_chain"), bool)
    ):
        blockers.append("scene_iteration.include_standard_chain must be a bool")
    programmatic_batch = scene_iteration.get("programmatic_batch")
    if "programmatic_batch" in scene_iteration and not isinstance(
        programmatic_batch,
        dict,
    ):
        blockers.append("scene_iteration.programmatic_batch must be a dict")
    elif isinstance(programmatic_batch, dict):
        blockers.extend(
            _scene_iteration_programmatic_execute_blockers(
                plan,
                scene_iteration,
                programmatic_batch,
                operation_kinds,
            )
        )
    pcg = scene_iteration.get("pcg")
    if "pcg" in scene_iteration and not isinstance(pcg, dict):
        blockers.append("scene_iteration.pcg must be a dict")
        return blockers
    if not isinstance(pcg, dict):
        return blockers

    if "spawn_pcg_graph_instance" not in operation_kinds:
        blockers.append(
            "scene_iteration.pcg requires spawn_pcg_graph_instance operation"
        )
    elif _operation_kind_count(operations, "spawn_pcg_graph_instance") != 1:
        blockers.append(
            "scene_iteration.pcg requires exactly one "
            "spawn_pcg_graph_instance operation"
        )
    if "execute_pcg_graph_instance" not in operation_kinds:
        blockers.append(
            "scene_iteration.pcg requires execute_pcg_graph_instance operation"
        )
    elif _operation_kind_count(operations, "execute_pcg_graph_instance") != 1:
        blockers.append(
            "scene_iteration.pcg requires exactly one "
            "execute_pcg_graph_instance operation"
        )
    pcg = scene_iteration["pcg"]
    blockers.extend(_scene_iteration_pcg_metadata_execute_blockers(pcg))
    expected_volume_ref = _scene_iteration_pcg_volume_ref(pcg)
    if "rollback" in plan and not isinstance(plan.get("rollback"), dict):
        blockers.append("scene_iteration rollback field must be a dict")
    elif (
        isinstance(plan.get("rollback"), dict)
        and "new_actors" in plan["rollback"]
        and not isinstance(plan["rollback"].get("new_actors"), list)
    ):
        blockers.append("scene_iteration.pcg rollback.new_actors must be a list")
    elif expected_volume_ref is not None and not _rollback_includes_actor_ref(
        plan,
        expected_volume_ref,
    ):
        blockers.append(
            "scene_iteration.pcg rollback.new_actors must include "
            "scene_iteration.pcg.volume_ref"
        )
    spawn_operation = _operation_by_kind(plan, "spawn_pcg_graph_instance")
    if spawn_operation is not None:
        if spawn_operation.get("tool") != PCG_SPAWN_GRAPH_TOOL:
            blockers.append(
                "scene_iteration.pcg spawn operation tool must be "
                "PCGToolset.PCGToolset.SpawnGraphInstance"
            )
        if spawn_operation.get("write_path") != WRITE_SCOPE:
            blockers.append(
                "scene_iteration.pcg spawn_pcg_graph_instance write_path must be "
                f"{WRITE_SCOPE}"
            )
        spawn_arguments = spawn_operation.get("arguments")
        if not isinstance(spawn_arguments, dict):
            blockers.append("scene_iteration.pcg spawn operation arguments must be a dict")
        else:
            if spawn_arguments.get("graph") != pcg.get("graph"):
                blockers.append(
                    "scene_iteration.pcg spawn operation graph must match "
                    "scene_iteration.pcg.graph"
                )
            if spawn_arguments.get("name") != pcg.get("name"):
                blockers.append(
                    "scene_iteration.pcg spawn operation name must match "
                    "scene_iteration.pcg.name"
                )
            if spawn_arguments.get("transform") != pcg.get("transform"):
                blockers.append(
                    "scene_iteration.pcg spawn operation transform must match "
                    "scene_iteration.pcg.transform"
                )
            if (
                isinstance(pcg.get("json_params"), str)
                and spawn_arguments.get("jsonParams") != pcg.get("json_params")
            ):
                blockers.append(
                    "scene_iteration.pcg spawn operation jsonParams must match "
                    "scene_iteration.pcg.json_params"
                )
    execute_operation = _operation_by_kind(plan, "execute_pcg_graph_instance")
    if execute_operation is not None:
        if execute_operation.get("tool") != PCG_EXECUTE_GRAPH_TOOL:
            blockers.append(
                "scene_iteration.pcg execute operation tool must be "
                "PCGToolset.PCGToolset.ExecuteGraphInstance"
            )
        if execute_operation.get("write_path") != WRITE_SCOPE:
            blockers.append(
                "scene_iteration.pcg execute_pcg_graph_instance write_path must be "
                f"{WRITE_SCOPE}"
            )
        execute_arguments = execute_operation.get("arguments")
        if not isinstance(execute_arguments, dict):
            blockers.append(
                "scene_iteration.pcg execute operation arguments must be a dict"
            )
        else:
            if "pCGVolume" not in execute_arguments:
                blockers.append(
                    "scene_iteration.pcg execute operation requires pCGVolume"
                )
            elif (
                expected_volume_ref is not None
                and execute_arguments.get("pCGVolume") != expected_volume_ref
            ):
                blockers.append(
                    "scene_iteration.pcg execute operation pCGVolume must match "
                    "scene_iteration.pcg.volume_ref"
                )
    return blockers


def _scene_iteration_pcg_metadata_execute_blockers(pcg: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if not _pcg_graph_ref_uses_package_asset_name(pcg.get("graph")):
        blockers.append("scene_iteration pcg graph ref must use Package.AssetName")
    pcg_name = pcg.get("name")
    if not isinstance(pcg_name, str) or not pcg_name.strip():
        blockers.append("scene_iteration.pcg.name must be a non-empty string")
    elif not pcg_name.startswith(ACTOR_PREFIX):
        blockers.append(f"scene_iteration.pcg.name must start with {ACTOR_PREFIX}")
    transform = pcg.get("transform")
    if not isinstance(transform, dict):
        blockers.append("scene_iteration.pcg.transform must be a dict")
    else:
        for key in ("location", "rotation", "scale"):
            if not _is_number_triplet(transform.get(key)):
                blockers.append(
                    f"scene_iteration.pcg.transform.{key} must contain exactly "
                    "3 numbers"
                )
    if "json_params" in pcg:
        blockers.extend(
            pcg_json_params_policy_errors(
                pcg.get("json_params"),
                "scene_iteration.pcg.json_params",
            )
        )
    if "volume_ref" not in pcg:
        blockers.append("scene_iteration.pcg.volume_ref is required")
        return blockers
    volume_ref = pcg.get("volume_ref")
    if not isinstance(volume_ref, dict):
        blockers.append("scene_iteration.pcg.volume_ref must be a dict")
        return blockers
    ref_path = volume_ref.get("refPath")
    if not isinstance(ref_path, str) or not ref_path.strip():
        blockers.append("scene_iteration.pcg.volume_ref.refPath must be a string")
        return blockers
    actor_name = _actor_name_from_ref_path(ref_path)
    if not actor_name.startswith(ACTOR_PREFIX):
        blockers.append(
            f"scene_iteration.pcg.volume_ref actor must start with {ACTOR_PREFIX}"
        )
    elif isinstance(pcg_name, str) and pcg_name.strip() and actor_name != pcg_name:
        blockers.append("scene_iteration.pcg.volume_ref actor must match pcg.name")
    return blockers


def _scene_iteration_programmatic_execute_blockers(
    plan: dict[str, Any],
    scene_iteration: dict[str, Any],
    programmatic_batch: dict[str, Any],
    operation_kinds: set[str],
) -> list[str]:
    blockers: list[str] = []
    batch_operations = programmatic_batch.get("operations")
    if not isinstance(batch_operations, list) or not batch_operations:
        blockers.append(
            "scene_iteration.programmatic_batch.operations must be a non-empty list"
        )
    else:
        blockers.extend(
            scene_iteration_programmatic_operation_policy_errors(batch_operations)
        )
    if "batch_scene_iteration_programmatic" not in operation_kinds:
        blockers.append(
            "scene_iteration.programmatic_batch requires "
            "batch_scene_iteration_programmatic operation"
        )
        return blockers
    if (
        _operation_kind_count(
            plan.get("operations") or [],
            "batch_scene_iteration_programmatic",
        )
        != 1
    ):
        blockers.append(
            "scene_iteration.programmatic_batch requires exactly one "
            "batch_scene_iteration_programmatic operation"
        )

    programmatic_operation = _operation_by_kind(
        plan,
        "batch_scene_iteration_programmatic",
    )
    if programmatic_operation is None:
        return blockers
    if programmatic_operation.get("tool") != PROGRAMMATIC_EXECUTE_TOOL:
        blockers.append(
            "scene_iteration.programmatic_batch operation tool must be "
            "ProgrammaticToolset.ProgrammaticToolset.Execute"
        )
    if programmatic_operation.get("requires_review") is not True:
        blockers.append("scene_iteration.programmatic_batch operation must require review")
    if programmatic_operation.get("write_path") != WRITE_SCOPE:
        blockers.append(
            "scene_iteration.programmatic_batch operation write_path must be "
            f"{WRITE_SCOPE}"
        )
    arguments = programmatic_operation.get("arguments")
    if not isinstance(arguments, dict):
        blockers.append(
            "scene_iteration.programmatic_batch operation arguments must be a dict"
        )
        return blockers
    try:
        assert_programmatic_toolset_payload_is_strict_dict_compatible(
            PROGRAMMATIC_EXECUTE_TOOL,
            arguments,
        )
    except ValueError as error:
        blockers.append(str(error))
    if arguments.get("operations") != programmatic_batch.get("operations"):
        blockers.append(
            "scene_iteration.programmatic_batch operation operations must match "
            "scene_iteration.programmatic_batch.operations"
        )
    context = arguments.get("context")
    if not isinstance(context, dict):
        blockers.append(
            "scene_iteration.programmatic_batch operation context must be a dict"
        )
        return blockers
    if context.get("write_scope") != WRITE_SCOPE:
        blockers.append(
            "scene_iteration.programmatic_batch operation context.write_scope must be "
            f"{WRITE_SCOPE}"
        )
    expected_mode = scene_iteration.get("mode") or "scene_iteration"
    if context.get("mode") != expected_mode:
        blockers.append(
            "scene_iteration.programmatic_batch operation context.mode must match "
            "scene_iteration.mode"
        )
    expected_shot_id = plan.get("shot_id")
    if isinstance(expected_shot_id, str) and context.get("shot_id") != expected_shot_id:
        blockers.append(
            "scene_iteration.programmatic_batch operation context.shot_id must match "
            "plan shot_id"
        )
    return blockers


def _rollback_includes_actor_ref(
    plan: dict[str, Any],
    actor_ref: Any,
) -> bool:
    actor_ref_path = _actor_ref_path(actor_ref)
    if not actor_ref_path:
        return False
    rollback = plan.get("rollback")
    if not isinstance(rollback, dict):
        return False
    for value in rollback.get("new_actors") or []:
        if _actor_ref_path(value) == actor_ref_path:
            return True
    return False


def _plan_rollback(plan: dict[str, Any]) -> dict[str, Any]:
    rollback = plan.get("rollback")
    return dict(rollback) if isinstance(rollback, dict) else {}


def _operation_by_kind(
    plan: dict[str, Any],
    kind: str,
) -> dict[str, Any] | None:
    for operation in plan.get("operations") or []:
        if isinstance(operation, dict) and operation.get("kind") == kind:
            return operation
    return None


def _operation_kind_count(operations: Any, kind: str) -> int:
    if not isinstance(operations, list):
        return 0
    return sum(
        1
        for operation in operations
        if isinstance(operation, dict) and operation.get("kind") == kind
    )


def _scene_iteration_pcg_volume_ref(pcg: dict[str, Any]) -> Any:
    return pcg.get("volume_ref")


def _pcg_graph_ref_uses_package_asset_name(graph_ref: Any) -> bool:
    ref_path = graph_ref.get("refPath") if isinstance(graph_ref, dict) else None
    if not isinstance(ref_path, str) or not ref_path.strip():
        return False
    asset_name = ref_path.rstrip("/").rsplit("/", 1)[-1]
    return "." in asset_name


def _actor_name_from_ref_path(ref_path: str) -> str:
    actor_name = ref_path
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name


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
        "required_review": _dangerous_required_reviews(plan),
        "signature": {
            "status": "unsigned",
            "required_reviewer": "human_reviewer",
            "signable_payload_hash": signable_payload_hash,
        },
    }


def _dangerous_required_reviews(plan: dict[str, Any]) -> list[str]:
    reviews = list(plan.get("requires_human_review") or [])
    scene_iteration = plan.get("scene_iteration")
    if (
        isinstance(scene_iteration, dict)
        and isinstance(scene_iteration.get("programmatic_batch"), dict)
    ):
        reviews.append(PROGRAMMATIC_SCENE_ITERATION_REVIEW)
    reviews.append("dangerous_tool_approval")
    return _dedupe_strings(reviews)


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


def _preflight_available_tools(
    plan: dict[str, Any],
    mcp_client: Any,
) -> tuple[dict[str, Any], list[str]]:
    required_tools = _required_operation_tools(plan)
    if not hasattr(mcp_client, "list_tools"):
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=[],
                missing_tools=[],
                schema_checked_tool_count=0,
                schema_unchecked_tools=required_tools,
                schema_errors=[],
                schema_fingerprints=[],
                error=None,
                reason="MCP client must expose tools/list for execute preflight",
            ),
            ["MCP client does not expose tools/list during execute preflight"],
        )

    try:
        tools = mcp_client.list_tools()
    except Exception as exc:  # noqa: BLE001 - surfaced as blocker evidence.
        error = str(exc)
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=[],
                missing_tools=required_tools,
                schema_checked_tool_count=0,
                schema_unchecked_tools=[],
                schema_errors=[],
                schema_fingerprints=[],
                error=error,
                reason="tools/list failed during execute preflight",
            ),
            [f"tools/list failed during execute preflight: {error}"],
        )

    tool_records = _tool_records_by_name(tools)
    available_tool_names = set(tool_records)
    schema_fingerprints = _required_tool_schema_fingerprints(
        required_tools,
        tool_records,
    )
    if not available_tool_names:
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=[],
                missing_tools=required_tools,
                schema_checked_tool_count=0,
                schema_unchecked_tools=[],
                schema_errors=[],
                schema_fingerprints=[],
                error=None,
                reason="tools/list returned no callable MCP tools",
            ),
            ["tools/list returned no callable MCP tools during execute preflight"],
        )

    missing_tools = [
        tool
        for tool in required_tools
        if tool not in available_tool_names
    ]
    if missing_tools:
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=sorted(available_tool_names),
                missing_tools=missing_tools,
                schema_checked_tool_count=0,
                schema_unchecked_tools=[],
                schema_errors=[],
                schema_fingerprints=schema_fingerprints,
                error=None,
                reason="required operation tools are missing",
            ),
            [
                "MCP execute preflight missing required tools: "
                + ", ".join(missing_tools)
            ],
        )

    duplicate_tool_errors = _duplicate_required_tool_errors(
        tools=tools,
        required_tools=required_tools,
    )
    schema_preflight = _operation_argument_schema_preflight(plan, tool_records)
    schema_errors = [
        *duplicate_tool_errors,
        *list(schema_preflight["schema_errors"]),
    ]
    if schema_errors:
        return (
            _mcp_tool_preflight_result(
                status="blocked",
                checked=True,
                required_tools=required_tools,
                available_tools=sorted(available_tool_names),
                missing_tools=[],
                schema_checked_tool_count=schema_preflight[
                    "schema_checked_tool_count"
                ],
                schema_unchecked_tools=schema_preflight["schema_unchecked_tools"],
                schema_errors=schema_errors,
                schema_fingerprints=schema_fingerprints,
                error=None,
                reason="required operation tool argument schemas do not match",
            ),
            [
                "MCP execute preflight found argument/schema mismatches: "
                + "; ".join(schema_errors)
            ],
        )
    return (
        _mcp_tool_preflight_result(
            status="passed",
            checked=True,
            required_tools=required_tools,
            available_tools=sorted(available_tool_names),
            missing_tools=[],
            schema_checked_tool_count=schema_preflight["schema_checked_tool_count"],
            schema_unchecked_tools=schema_preflight["schema_unchecked_tools"],
            schema_errors=[],
            schema_fingerprints=schema_fingerprints,
            error=None,
            reason="all required operation tools are callable",
        ),
        [],
    )


def _mcp_tool_preflight_skipped(
    plan: dict[str, Any],
    *,
    reason: str,
) -> dict[str, Any]:
    return _mcp_tool_preflight_result(
        status="skipped",
        checked=False,
        required_tools=_required_operation_tools(plan),
        available_tools=[],
        missing_tools=[],
        schema_checked_tool_count=0,
        schema_unchecked_tools=_required_operation_tools(plan),
        schema_errors=[],
        schema_fingerprints=[],
        error=None,
        reason=reason,
    )


def _mcp_tool_preflight_result(
    *,
    status: str,
    checked: bool,
    required_tools: list[str],
    available_tools: list[str],
    missing_tools: list[str],
    schema_checked_tool_count: int,
    schema_unchecked_tools: list[str],
    schema_errors: list[str],
    schema_fingerprints: list[dict[str, Any]],
    error: str | None,
    reason: str,
) -> dict[str, Any]:
    return {
        "status": status,
        "checked": checked,
        "reason": reason,
        "required_tools": list(required_tools),
        "available_tool_count": len(available_tools),
        "available_tools": list(available_tools),
        "missing_tools": list(missing_tools),
        "schema_checked_tool_count": schema_checked_tool_count,
        "schema_unchecked_tools": list(schema_unchecked_tools),
        "schema_errors": list(schema_errors),
        "schema_fingerprints": list(schema_fingerprints),
        "error": error,
    }


def _tool_records_by_name(tools: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(tools, list):
        return {}

    records: dict[str, dict[str, Any]] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name")
        if isinstance(name, str) and name.strip():
            records[name] = tool
    return records


def _duplicate_required_tool_errors(
    *,
    tools: Any,
    required_tools: list[str],
) -> list[str]:
    if not isinstance(tools, list):
        return []

    required_tool_names = set(required_tools)
    counts: dict[str, int] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name")
        if isinstance(name, str) and name.strip() and name in required_tool_names:
            counts[name] = counts.get(name, 0) + 1

    return [
        f"{name} appears {count} times in tools/list"
        for name, count in sorted(counts.items())
        if count > 1
    ]


def _operation_argument_schema_preflight(
    plan: dict[str, Any],
    tool_records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    checked_tools: set[str] = set()
    unchecked_tools: set[str] = set()
    errors: list[str] = []

    for operation in plan.get("operations") or []:
        if not isinstance(operation, dict):
            continue
        tool = operation.get("tool")
        arguments = operation.get("arguments")
        if not isinstance(tool, str):
            continue
        schema = tool_records.get(tool, {}).get("inputSchema")
        if not isinstance(schema, dict):
            unchecked_tools.add(tool)
            errors.append(f"{tool} inputSchema must be a JSON object")
            continue
        checked_tools.add(tool)
        if "object" not in _schema_types(schema.get("type")):
            errors.append(f"{tool} inputSchema top-level type must include object")
            continue
        shape_errors = _input_schema_shape_errors(tool=tool, schema=schema)
        if shape_errors:
            errors.extend(shape_errors)
            continue
        contract_errors = _tool_specific_schema_contract_errors(
            tool=tool,
            schema=schema,
            arguments=arguments,
        )
        if contract_errors:
            errors.extend(contract_errors)
            continue
        errors.extend(
            _schema_value_errors(
                tool=tool,
                value=arguments,
                schema=schema,
                path="arguments",
            )
        )
        errors.extend(
            _tool_specific_argument_contract_errors(
                tool=tool,
                arguments=arguments,
            )
        )

    return {
        "schema_checked_tool_count": len(checked_tools),
        "schema_unchecked_tools": sorted(unchecked_tools),
        "schema_errors": errors,
    }


def _input_schema_shape_errors(
    *,
    tool: str,
    schema: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    errors.extend(
        _schema_shape_errors(
            tool=tool,
            schema=schema,
            path="inputSchema",
        )
    )
    return errors


def _schema_shape_errors(
    *,
    tool: str,
    schema: dict[str, Any],
    path: str,
) -> list[str]:
    errors: list[str] = []
    errors.extend(
        _schema_type_shape_errors(
            tool=tool,
            schema=schema,
            path=path,
        )
    )

    if "required" in schema:
        required = schema["required"]
        if (
            not isinstance(required, list)
            or any(not isinstance(key, str) or not key for key in required)
        ):
            errors.append(f"{tool} inputSchema required must be a list of strings")

    if "properties" in schema:
        properties = schema["properties"]
        if not isinstance(properties, dict):
            errors.append(f"{tool} {path} properties must be a JSON object")
        else:
            for key, subschema in properties.items():
                if not isinstance(key, str) or not key:
                    errors.append(
                        f"{tool} {path} properties keys must be non-empty strings"
                    )
                    continue
                if not isinstance(subschema, dict):
                    errors.append(
                        f"{tool} {path} properties.{key} must be a JSON object"
                    )
                    continue
                errors.extend(
                    _schema_shape_errors(
                        tool=tool,
                        schema=subschema,
                        path=f"{path} properties.{key}",
                    )
                )

    if "additionalProperties" in schema:
        additional_properties = schema["additionalProperties"]
        if not isinstance(additional_properties, (bool, dict)):
            errors.append(
                f"{tool} {path} additionalProperties must be a boolean or JSON object"
            )
        elif isinstance(additional_properties, dict):
            errors.extend(
                _schema_shape_errors(
                    tool=tool,
                    schema=additional_properties,
                    path=f"{path} additionalProperties",
                )
            )

    if "items" in schema:
        item_schema = schema["items"]
        if not isinstance(item_schema, dict):
            errors.append(f"{tool} {path}.items must be a JSON object")
        else:
            errors.extend(
                _schema_shape_errors(
                    tool=tool,
                    schema=item_schema,
                    path=f"{path}.items",
                )
            )

    return errors


def _tool_specific_schema_contract_errors(
    *,
    tool: str,
    schema: dict[str, Any],
    arguments: Any,
) -> list[str]:
    required_keys_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: ("graph", "name", "transform"),
        PCG_EXECUTE_GRAPH_TOOL: ("pCGVolume",),
    }
    nested_required_keys_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: {
            "graph": ("refPath",),
            "transform": ("location", "rotation", "scale"),
        },
        PCG_EXECUTE_GRAPH_TOOL: {
            "pCGVolume": ("refPath",),
        },
    }
    nested_child_types_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: {
            ("graph", "refPath"): "string",
            ("transform", "location"): "array",
            ("transform", "rotation"): "array",
            ("transform", "scale"): "array",
        },
        PCG_EXECUTE_GRAPH_TOOL: {
            ("pCGVolume", "refPath"): "string",
        },
    }
    nested_array_item_types_by_tool = {
        PCG_SPAWN_GRAPH_TOOL: {
            ("transform", "location"): "number",
            ("transform", "rotation"): "number",
            ("transform", "scale"): "number",
        },
    }
    required_keys = required_keys_by_tool.get(tool)
    if required_keys is None:
        return []

    required = schema.get("required")
    properties = schema.get("properties")
    errors: list[str] = []
    for key in required_keys:
        if not isinstance(required, list) or key not in required:
            errors.append(f"{tool} inputSchema must require key '{key}'")
        if not isinstance(properties, dict) or key not in properties:
            errors.append(f"{tool} inputSchema must define property '{key}'")
    if not isinstance(properties, dict):
        return errors

    nested_required_keys = nested_required_keys_by_tool.get(tool, {})
    for parent_key, child_keys in nested_required_keys.items():
        parent_schema = properties.get(parent_key)
        if not isinstance(parent_schema, dict):
            continue
        parent_required = parent_schema.get("required")
        parent_properties = parent_schema.get("properties")
        for child_key in child_keys:
            if (
                not isinstance(parent_required, list)
                or child_key not in parent_required
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}' "
                    f"must require key '{child_key}'"
                )
            if (
                not isinstance(parent_properties, dict)
                or child_key not in parent_properties
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}' "
                    f"must define property '{child_key}'"
                )
            child_schema = (
                parent_properties.get(child_key)
                if isinstance(parent_properties, dict)
                else None
            )
            if not isinstance(child_schema, dict):
                continue
            expected_type = nested_child_types_by_tool.get(tool, {}).get(
                (parent_key, child_key)
            )
            if expected_type and expected_type not in _schema_types(
                child_schema.get("type")
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}.{child_key}' "
                    f"type must include {expected_type}"
                )
            expected_item_type = nested_array_item_types_by_tool.get(tool, {}).get(
                (parent_key, child_key)
            )
            item_schema = child_schema.get("items")
            if expected_item_type and (
                not isinstance(item_schema, dict)
                or expected_item_type not in _schema_types(item_schema.get("type"))
            ):
                errors.append(
                    f"{tool} inputSchema property '{parent_key}.{child_key}' "
                    f"items type must include {expected_item_type}"
                )
    if (
        tool == PCG_SPAWN_GRAPH_TOOL
        and isinstance(arguments, dict)
        and "jsonParams" in arguments
    ):
        json_params_schema = properties.get("jsonParams")
        if not isinstance(json_params_schema, dict):
            errors.append(f"{tool} inputSchema must define property 'jsonParams'")
        elif "string" not in _schema_types(json_params_schema.get("type")):
            errors.append(
                f"{tool} inputSchema property 'jsonParams' type must include string"
            )
    return errors


def _tool_specific_argument_contract_errors(
    *,
    tool: str,
    arguments: Any,
) -> list[str]:
    if tool == PCG_SPAWN_GRAPH_TOOL:
        return _pcg_spawn_argument_contract_errors(tool, arguments)
    if tool == PCG_EXECUTE_GRAPH_TOOL:
        return _pcg_execute_argument_contract_errors(tool, arguments)
    return []


def _pcg_spawn_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    graph = arguments.get("graph")
    graph_ref_path = graph.get("refPath") if isinstance(graph, dict) else None
    if isinstance(graph_ref_path, str) and graph_ref_path.strip():
        asset_name = graph_ref_path.rstrip("/").rsplit("/", 1)[-1]
        if "." not in asset_name:
            errors.append(f"{tool} arguments.graph.refPath must use Package.AssetName")
    name = arguments.get("name")
    if isinstance(name, str) and name.strip() and not name.startswith(ACTOR_PREFIX):
        errors.append(f"{tool} arguments.name must start with {ACTOR_PREFIX}")
    transform = arguments.get("transform")
    if isinstance(transform, dict):
        for key in ("location", "rotation", "scale"):
            if key not in transform:
                continue
            if not _is_number_triplet(transform.get(key)):
                errors.append(
                    f"{tool} arguments.transform.{key} must contain exactly "
                    "3 numbers"
                )
    if "jsonParams" in arguments:
        errors.extend(
            pcg_json_params_policy_errors(
                arguments.get("jsonParams"),
                f"{tool} arguments.jsonParams",
            )
        )
    return errors


def _pcg_execute_argument_contract_errors(
    tool: str,
    arguments: Any,
) -> list[str]:
    if not isinstance(arguments, dict):
        return []
    errors: list[str] = []
    volume = arguments.get("pCGVolume")
    ref_path = volume.get("refPath") if isinstance(volume, dict) else None
    if isinstance(ref_path, str) and ref_path.strip():
        if ref_path.startswith("/Game/") and not ref_path.startswith(
            "/Game/AI_Drafts/"
        ):
            errors.append(
                f"{tool} arguments.pCGVolume.refPath must stay under "
                "/Game/AI_Drafts/"
            )
        if not _is_draft_actor_ref(ref_path):
            errors.append(
                f"{tool} arguments.pCGVolume actor must start with "
                f"{ACTOR_PREFIX}"
            )
    return errors


def _is_number_triplet(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in value
        )
    )


def _schema_type_shape_errors(
    *,
    tool: str,
    schema: dict[str, Any],
    path: str,
) -> list[str]:
    if "type" not in schema:
        return []

    raw_type = schema["type"]
    errors: list[str] = []
    if not (
        (isinstance(raw_type, str) and raw_type)
        or (
            isinstance(raw_type, list)
            and all(isinstance(item, str) and item for item in raw_type)
        )
    ):
        return [
            f"{tool} {path} type must be a non-empty string or "
            "list of non-empty strings"
        ]

    for expected_type in _schema_types(raw_type):
        if expected_type not in JSON_SCHEMA_TYPES:
            errors.append(
                f"{tool} {path} type contains unsupported JSON type "
                f"'{expected_type}'"
            )
    return errors


def _required_tool_schema_fingerprints(
    required_tools: list[str],
    tool_records: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    fingerprints: list[dict[str, Any]] = []
    for tool in required_tools:
        schema = tool_records.get(tool, {}).get("inputSchema")
        if not isinstance(schema, dict):
            continue
        required = schema.get("required")
        properties = schema.get("properties")
        additional_properties = schema.get("additionalProperties")
        fingerprints.append(
            {
                "tool": tool,
                "input_schema_hash": _stable_hash(schema),
                "top_level_type": _schema_fingerprint_type(schema.get("type")),
                "required_keys": sorted(
                    key for key in required if isinstance(key, str)
                )
                if isinstance(required, list)
                else [],
                "property_keys": sorted(
                    key for key in properties if isinstance(key, str)
                )
                if isinstance(properties, dict)
                else [],
                "additional_properties": (
                    additional_properties
                    if isinstance(additional_properties, bool)
                    else None
                ),
            }
        )
    return fingerprints


def _schema_fingerprint_type(value: Any) -> str | list[str]:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return ""


def _schema_value_errors(
    *,
    tool: str,
    value: Any,
    schema: dict[str, Any],
    path: str,
) -> list[str]:
    errors: list[str] = []
    expected_types = _schema_types(schema.get("type"))
    if expected_types and not _value_matches_schema_types(value, expected_types):
        expected = "/".join(expected_types)
        actual = _json_type_name(value)
        return [f"{tool} {path} expected {expected}, got {actual}"]

    if isinstance(value, dict):
        required = schema.get("required")
        if isinstance(required, list):
            for key in required:
                if isinstance(key, str) and key not in value:
                    errors.append(f"{tool} {path} missing required key '{key}'")

        properties = schema.get("properties")
        properties = properties if isinstance(properties, dict) else {}
        if schema.get("additionalProperties") is False:
            for key in sorted(set(value) - set(properties)):
                errors.append(f"{tool} {path} has unsupported key '{key}'")
        elif isinstance(schema.get("additionalProperties"), dict):
            additional_properties = schema["additionalProperties"]
            for key in sorted(set(value) - set(properties)):
                errors.extend(
                    _schema_value_errors(
                        tool=tool,
                        value=value[key],
                        schema=additional_properties,
                        path=f"{path}.{key}",
                    )
                )

        for key, subschema in properties.items():
            if key not in value or not isinstance(key, str):
                continue
            if isinstance(subschema, dict):
                errors.extend(
                    _schema_value_errors(
                        tool=tool,
                        value=value[key],
                        schema=subschema,
                        path=f"{path}.{key}",
                    )
                )

    if isinstance(value, list):
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                errors.extend(
                    _schema_value_errors(
                        tool=tool,
                        value=item,
                        schema=item_schema,
                        path=f"{path}[{index}]",
                    )
                )

    return errors


def _schema_types(value: Any) -> list[str]:
    if isinstance(value, str) and value:
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str) and item]
    return []


def _value_matches_schema_types(value: Any, expected_types: list[str]) -> bool:
    return any(
        _value_matches_schema_type(value, expected)
        for expected in expected_types
    )


def _value_matches_schema_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
        )
    if expected_type == "null":
        return value is None
    return True


def _json_type_name(value: Any) -> str:
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if value is None:
        return "null"
    return type(value).__name__


def _required_operation_tools(plan: dict[str, Any]) -> list[str]:
    return _dedupe_strings(
        [
            str(operation.get("tool") or "")
            for operation in plan.get("operations") or []
            if isinstance(operation, dict)
            and isinstance(operation.get("tool"), str)
            and str(operation.get("tool")).strip()
        ]
    )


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
